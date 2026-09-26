#!/usr/bin/env python3
"""Взводит флаг cont-after-reset для ТЕКУЩЕЙ сессии pi (ночная автономная работа).

Расширение pi-billing-window слушает arms-файл живым poller'ом, поэтому
достаточно записать туда запись под ключом = путь к файлу сессии.
Запись содержит поле repeat — сколько раз расширению разрешено прислать
«продолжи» после сбросов 2ч-окна: repeat=1 — старое одноразовое
поведение, repeat=20 — работа на всю ночь. Вызывать скрипт достаточно
ОДИН раз; повторный вызов сбрасывает счётчик (и продлевает expiresAt).

С флагом --watchdog дополнительно (второй слой защиты, работает и после
смерти pi-процесса) записывается конфиг внешнего сторожа
~/.pi/agent/night-watchdog.json (docs/night-watchdog-spec.md §1) и
детачем запускается `night_watchdog.py --loop` (не ждём; Task Scheduler
покроет пропуск, если запуск не удался). Повторный вызов --watchdog
перезаписывает конфиг — это штатный перевзвод.

--off — штатное окончание ночи: удаляет arms-запись текущей сессии И
конфиг сторожа (если его sessionKey совпадает с ключом текущей сессии).
Запущенный `--loop` при этом НЕ убивается принудительно: сторож
завершается сам по своим стоп-решениям (в т.ч. stop:disarmed — исчезла
arms-запись), а после удаления конфига его проверки становятся
холостыми (check_once() -> None: ни spawn, ни записей). Дополнительное
поле вида "active": false сознательно не вводится — удаление конфига и
есть сигнал снятия.

Использование (из сессии pi в каталоге проекта):
    python scripts/arm_cont_after_reset.py                # взвести (repeat=1)
    python scripts/arm_cont_after_reset.py --repeat 20    # на всю ночь
    python scripts/arm_cont_after_reset.py --repeat 20 --watchdog
                                    # + внешний сторож (конфиг + --loop)
    python scripts/arm_cont_after_reset.py --off          # снять всё
    python scripts/arm_cont_after_reset.py --status       # показать состояние
"""
import json
import os
import subprocess
import sys
import tempfile
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    import night_watchdog as nw
except ImportError:  # импорт не из каталога scripts
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import night_watchdog as nw

HOME = os.path.expanduser("~")
ARMS = os.path.join(HOME, ".pi", "agent", "pi-billing-window-arms.json")
STATE = os.path.join(HOME, ".pi", "agent", "pi-billing-window.json")
WATCHDOG_CONFIG = nw.CONFIG_PATH  # ~/.pi/agent/night-watchdog.json
WATCHDOG_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "night_watchdog.py")
TTL_MS = 8 * 60 * 60 * 1000  # как ARMS_TTL_MS в расширении

# Поля конфига сторожа по спеке §1
WD_PROMPT = "продолжи"
WD_GRACE_MS = 60_000
WD_SLACK_MS = 480_000
WD_QUIET_SEC = 180
WD_STOP_FILE = "build/test/night_status.json"
WD_STOP_KEY = "tasks.settings_form.status"
WD_STOP_VALUE = "done"


def session_id_of(session_key: str) -> str:
    """sessionId (uuid) из ключа сессии. Ключ = путь к .jsonl; uuid —
    предпоследний токен перед ".jsonl" (последний токен — само
    расширение): <префикс>_<uuid>.jsonl."""
    base = os.path.basename(session_key)
    if base.endswith(".jsonl"):
        base = base[: -len(".jsonl")]
    return base.split("_")[-1]


def sessions_dir() -> str:
    """Каталог сессий текущего cwd: в его новейшем .jsonl первая строка
    содержит {"type": "session", "cwd": <наш cwd>}."""
    base = os.path.join(HOME, ".pi", "agent", "sessions")
    cwd = os.path.normcase(os.getcwd())
    best = None  # (mtime, path)
    for name in os.listdir(base):
        d = os.path.join(base, name)
        if not os.path.isdir(d):
            continue
        files = [f for f in os.listdir(d) if f.endswith(".jsonl")]
        if not files:
            continue
        newest = max(files, key=lambda f: os.path.getmtime(os.path.join(d, f)))
        fp = os.path.join(d, newest)
        try:
            with open(fp, encoding="utf-8") as f:
                first = json.loads(f.readline())
            if first.get("type") == "session" and first.get("cwd", "").lower().replace("\\", "/") == cwd.replace("\\", "/").lower():
                mtime = os.path.getmtime(fp)
                if best is None or mtime > best[0]:
                    best = (mtime, fp)
        except Exception:
            continue
    if best is None:
        raise SystemExit("не нашёл сессию для cwd " + cwd)
    return best[1]


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def write_arms_atomic(arms, path=ARMS):
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(arms, f, indent=2)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def arm_arms(key, repeat, *, now_ms=None, arms_path=ARMS, state_path=STATE):
    """Записать arms-запись сессии (старое поведение взвода). Возвращает запись."""
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    arms = read_json(arms_path)
    arms[key] = {
        "repeat": repeat,
        "armedAt": now_ms,
        "lastResetAtAtArm": int(read_json(state_path).get("lastResetAt", 0)),
        "expiresAt": now_ms + TTL_MS,
    }
    write_arms_atomic(arms, arms_path)
    return arms[key]


def arm_watchdog_config(session_key, *, repeat=1, cwd=None, now_ms=None,
                        config_path=WATCHDOG_CONFIG, pi_command=None):
    """Записать конфиг night-watchdog (docs/night-watchdog-spec.md §1).

    Повторный вызов перезаписывает конфиг целиком (перевзвод).
    piCommand записывается РЕЗОЛЬВНУТЫМ (night_watchdog.resolve_pi_command);
    pi_command — явное переопределение для тестов. Если pi не найден,
    возвращает None (конфиг не пишется).
    """
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    if cwd is None:
        cwd = os.getcwd()
    if pi_command is None:
        pi_command = nw.resolve_pi_command()
        if not pi_command:
            return None
    cfg = {
        "sessionKey": session_key,
        "sessionId": session_id_of(session_key),
        "cwd": cwd,
        "piCommand": list(pi_command),
        "prompt": WD_PROMPT,
        "repeat": int(repeat),
        "fired": 0,
        "armedAt": int(now_ms),
        "until": int(now_ms) + max(12 * 3600_000, int(repeat) * 2 * 3600_000),
        "graceMs": WD_GRACE_MS,
        "slackMs": WD_SLACK_MS,
        "quietSec": WD_QUIET_SEC,
        "stopFile": WD_STOP_FILE,
        "stopKey": WD_STOP_KEY,
        "stopValue": WD_STOP_VALUE,
    }
    nw.write_json_atomic(config_path, cfg)
    return cfg


def spawn_watchdog_loop(*, script_path=WATCHDOG_SCRIPT, cwd=None,
                        log_name=nw.LOG_NAME):
    """Запустить `night_watchdog.py --loop` детачем и НЕ ждать.

    Windows: DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP; POSIX:
    start_new_session. stdout/stderr — ДОПОЛНЯТЬ в <cwd>/build/test/<log_name>.
    Ошибки запуска не роняют скрипт (Task Scheduler покроет пропуски).
    Возвращает True при успехе, иначе None.
    """
    if cwd is None:
        cwd = os.getcwd()
    if not os.path.exists(script_path):
        print(f"watchdog: скрипт не найден, --loop не запущен: {script_path}")
        return None
    log_path = os.path.join(cwd, "build", "test", log_name)
    try:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        extra = {}
        if os.name == "nt":
            extra["creationflags"] = (subprocess.DETACHED_PROCESS
                                      | subprocess.CREATE_NEW_PROCESS_GROUP)
        else:
            extra["start_new_session"] = True
        with open(log_path, "a", encoding="utf-8") as log:
            ts = time.strftime("%Y-%m-%d %H:%M:%S")
            log.write(f"\n[{ts}] ARM: запуск night_watchdog --loop (cwd={cwd})\n")
            log.flush()
            subprocess.Popen([sys.executable, script_path, "--loop"],
                             cwd=cwd, stdin=subprocess.DEVNULL,
                             stdout=log, stderr=subprocess.STDOUT, **extra)
        return True
    except Exception as exc:
        print(f"watchdog: --loop не запущен ({exc!r}); Task Scheduler покроет")
        return None


def disarm_watchdog(session_key, *, arms_path=ARMS,
                    config_path=WATCHDOG_CONFIG):
    """Штатное снятие (--off): удалить arms-запись сессии И конфиг сторожа.

    Конфиг удаляется только если его sessionKey совпадает с ключом
    текущей сессии (чужой не трогаем). Запущенный `--loop` НЕ убивается:
    он завершается сам по стоп-решениям сторожа (stop:disarmed и др.),
    а после удаления конфига его проверки холостые (check_once -> None).
    Поле "active": false сознательно не вводится — удаление конфига и
    есть сигнал снятия. Возвращает {"arms": bool, "config": bool}.
    """
    removed = {"arms": False, "config": False}
    arms = read_json(arms_path)
    if isinstance(arms, dict) and session_key in arms:
        del arms[session_key]
        write_arms_atomic(arms, arms_path)
        removed["arms"] = True
    cfg = nw.read_config(config_path)
    if cfg is not None and cfg.get("sessionKey") == session_key:
        try:
            os.unlink(config_path)
            removed["config"] = True
        except FileNotFoundError:
            pass
    return removed


def parse_repeat(argv) -> int:
    """--repeat N (или --repeat=N), N >= 1, по умолчанию 1."""
    repeat = 1
    for i, arg in enumerate(argv):
        val = None
        if arg == "--repeat":
            if i + 1 >= len(argv):
                raise SystemExit("--repeat: не указано число")
            val = argv[i + 1]
        elif arg.startswith("--repeat="):
            val = arg.split("=", 1)[1]
        if val is None:
            continue
        try:
            repeat = int(val)
        except ValueError:
            raise SystemExit(f"--repeat: не число: {val!r}")
        if repeat < 1:
            raise SystemExit(f"--repeat: должно быть >= 1, получено {repeat}")
    return repeat


def main():
    key = sessions_dir()
    now = int(time.time() * 1000)

    if "--status" in sys.argv:
        arms = read_json(ARMS)
        a = arms.get(key)
        state = read_json(STATE)
        print(f"session key: {key}")
        print(f"armed:       {bool(a)}")
        if a:
            print(f"repeat:      {a.get('repeat', 1)}")
            print(json.dumps(a, indent=2))
        print(f"state.resetCount={state.get('resetCount')} "
              f"lastResetAt={state.get('lastResetAt')}")
        wcfg = nw.read_config(WATCHDOG_CONFIG)
        if wcfg is not None:
            print("watchdog:   взведён")
            print(json.dumps(wcfg, indent=2, ensure_ascii=False))
        else:
            print("watchdog:   нет конфига")
        return

    if "--off" in sys.argv:
        removed = disarm_watchdog(key)
        print(f"DISARMED cont-after-reset: {key}")
        print(f"arms-запись удалена: {removed['arms']}; "
              f"watchdog-конфиг удалён: {removed['config']}")
        if not removed["config"] and nw.read_config(WATCHDOG_CONFIG) is not None:
            print("watchdog-конфиг остался: чужой sessionKey")
        return

    repeat = parse_repeat(sys.argv)
    arm_arms(key, repeat, now_ms=now)
    print(f"ARMED cont-after-reset: {key}")
    print(f"repeat={repeat} (продолжений до истечения TTL 8ч)")
    print("Сработает на ближайшем сбросе 2ч-окна; повторный взвод нужен "
         "только для сброса счётчика.")
    if "--watchdog" in sys.argv:
        wcfg = arm_watchdog_config(key, repeat=repeat, now_ms=now)
        if wcfg is None:
            print("watchdog: pi не найден (PATH/APPDATA) — конфиг НЕ записан")
        else:
            print(f"watchdog ARMED: sessionId={wcfg['sessionId']} "
                  f"repeat={wcfg['repeat']} until={wcfg['until']}")
            spawn_watchdog_loop()


if __name__ == "__main__":
    main()
