#!/usr/bin/env python3
"""Night watchdog — внешний сторож ночной pi-сессии (docs/night-watchdog-spec.md §1).

Работает ВНЕ живого pi-процесса: периодически проверяет состояние 2ч-окна
billing-расширения (~/.pi/agent/pi-billing-window.json). Если граница окна
прошла, а lastResetAt не продвинулся за границу (живого процесса нет) и
сессия молчит дольше quietSec — перезапускает сессию headless:

    pi --session <uuid> --print "продолжи"

Режимы:
    --once    одна проверка и выход (для Task Scheduler)
    --loop    вечный цикл, проверка каждые 60 с (детач из arm-скрипта)
    --status  печать конфига и последнего решения

Неизвестный флаг/аргумент — понятная ошибка в stdout и rc=2 (раньше всё
молча трактовалось как --once).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOME = os.path.expanduser("~")
CONFIG_PATH = os.path.join(HOME, ".pi", "agent", "night-watchdog.json")
LOCK_PATH = os.path.join(HOME, ".pi", "agent", "night-watchdog.lock")
STATE_PATH = os.path.join(HOME, ".pi", "agent", "pi-billing-window.json")
ARMS_PATH = os.path.join(HOME, ".pi", "agent", "pi-billing-window-arms.json")

LOCK_STALE_SEC = 120
LOOP_INTERVAL_SEC = 60
# Выход --loop после стольких подряд None от check_once (конфиг удалён,
# например arm_cont_after_reset.py --off). Одиночный None — гонка записи,
# счётчик сбрасывается любым не-None решением.
LOOP_NONE_EXIT_STREAK = 5
# Сколько тиков ждать взвод при stop:disarmed на старте (гонка arm↔watchdog).
DISARMED_WAIT_TICKS = 10
DEFAULT_GRACE_MS = 60_000
DEFAULT_SLACK_MS = 480_000
DEFAULT_QUIET_SEC = 180
DEFAULT_REPEAT = 20
DEFAULT_PROMPT = "продолжи"

LOG_DIR_PARTS = ("build", "test")
LOG_NAME = "watchdog.log"
STATUS_NAME = "watchdog_status.json"


# ---------------------------------------------------------------- ядро ----

def decide(state, cfg, now_ms, *, armed, stop_satisfied, quiet) -> str:
    """Чистое ядро решения. "fire" | "wait:<причина>" | "stop:<причина>".

    Порядок веток фиксирован спекой:
    1. стоп-условия (repeat-exhausted, until — если задан, disarmed,
       done-marker);
    2. нет состояния окна -> wait:no-state;
    3. boundary = windowStartedAt + windowMs;
    4. lastResetAt >= boundary -> wait:window-alive;
    5. now < boundary + graceMs + slackMs -> wait:too-early;
    6. not quiet -> wait:session-busy;
    7. иначе fire.
    """
    if cfg.get("fired", 0) >= cfg.get("repeat", DEFAULT_REPEAT):
        return "stop:repeat-exhausted"
    until = cfg.get("until")
    if until is not None and now_ms >= int(until):  # нет ключа/None = нет дедлайна
        return "stop:until"
    if not armed:
        return "stop:disarmed"
    if stop_satisfied:
        return "stop:done-marker"
    if state is None:
        return "wait:no-state"
    boundary = state.get("windowStartedAt", 0) + state.get("windowMs", 0)
    if state.get("lastResetAt", 0) >= boundary:
        return "wait:window-alive"
    if now_ms < boundary + cfg.get("graceMs", DEFAULT_GRACE_MS) + cfg.get("slackMs", DEFAULT_SLACK_MS):
        return "wait:too-early"
    if not quiet:
        return "wait:session-busy"
    return "fire"


def build_spawn_command(cfg) -> list:
    """argv запуска headless-продолжения: piCommand + [--session, id, --print, prompt]."""
    return list(cfg.get("piCommand") or []) + [
        "--session", str(cfg.get("sessionId", "")),
        "--print", str(cfg.get("prompt", DEFAULT_PROMPT)),
    ]


# ------------------------------------------------------------ файловые ----

def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def read_config(path=CONFIG_PATH):
    """Конфиг сторожа или None, если файла нет/битый."""
    data = read_json(path)
    return data if isinstance(data, dict) else None


def read_state(path=STATE_PATH):
    """Состояние окна или None."""
    data = read_json(path)
    return data if isinstance(data, dict) else None


def write_json_atomic(path, data):
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def acquire_lock(path, *, now=None, stale_sec=LOCK_STALE_SEC) -> bool:
    """Захват lock-файла (O_CREAT|O_EXCL). Протухший (старше stale_sec) —
    снять и перехватить. Чужой свежий lock -> False."""
    if now is None:
        now = time.time()
    for _ in range(3):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            pass
        except OSError:
            return False
        else:
            try:
                os.write(fd, str(os.getpid()).encode("ascii"))
            finally:
                os.close(fd)
            return True
        try:
            age = now - os.path.getmtime(path)
        except OSError:
            continue  # исчез между проверками — попробуем снова
        if age <= stale_sec:
            return False
        try:
            os.unlink(path)
        except OSError:
            return False
    return False


def release_lock(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def get_by_dotted_path(obj, dotted):
    """Достать значение по точечному пути ("tasks.settings_form.status"); None, если нет."""
    cur = obj
    for part in str(dotted).split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def log_line(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {text}\n")


# ------------------------------------------------------------ обёртки ----

def is_armed(arms_path, session_key) -> bool:
    """Arms-запись для sessionKey ещё существует? (TTL контролирует расширение.)"""
    arms = read_json(arms_path, default={})
    return isinstance(arms, dict) and session_key in arms


def is_quiet(cfg, now=None) -> bool:
    """Сессия молчит: возраст mtime sessionKey >= quietSec (нет файла = quiet)."""
    key = cfg.get("sessionKey")
    if not key:
        return True
    if now is None:
        now = time.time()
    try:
        mtime = os.path.getmtime(key)
    except OSError:
        return True
    return (now - mtime) >= cfg.get("quietSec", DEFAULT_QUIET_SEC)


def stop_satisfied(cfg, cwd=None) -> bool:
    """stopFile (JSON) -> значение по точечному пути stopKey == stopValue?
    Отсутствие файла/ключа = False."""
    stop_file = cfg.get("stopFile")
    stop_key = cfg.get("stopKey")
    stop_value = cfg.get("stopValue")
    if not stop_file or not stop_key:
        return False
    path = stop_file if os.path.isabs(stop_file) else os.path.join(cwd or os.getcwd(), stop_file)
    data = read_json(path)
    if not isinstance(data, dict):
        return False
    return get_by_dotted_path(data, stop_key) == stop_value


def resolve_pi_command(cfg=None, env=None) -> "list | None":
    """cfg.piCommand -> shutil.which("pi") -> ["node", <APPDATA>/.../cli.js] -> None."""
    if cfg:
        cmd = cfg.get("piCommand")
        if cmd:
            return list(cmd)
    if env is None:
        env = os.environ
    found = shutil.which("pi")
    if found:
        return [found]
    appdata = env.get("APPDATA")
    if appdata:
        cli = os.path.join(appdata, "npm", "node_modules", "@earendil-works",
                           "pi-coding-agent", "dist", "bundle", "cli.js")
        if os.path.exists(cli):
            return ["node", cli]
    return None


def spawn_detached(cmd, cwd, log_path):
    """Отдельный детач-процесс, stdout/stderr -> append в log_path. Не ждать."""
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    extra = {}
    if os.name == "nt":
        extra["creationflags"] = (getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
                                  | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200))
    else:
        extra["start_new_session"] = True
    with open(log_path, "a", encoding="utf-8") as log:
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        log.write(f"\n[{ts}] SPAWN: {' '.join(cmd)} (cwd={cwd})\n")
        log.flush()
        subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL,
                         stdout=log, stderr=subprocess.STDOUT, **extra)


def fire(cfg, now_ms, *, config_path=CONFIG_PATH, lock_path=LOCK_PATH):
    """Действие fire: под lock — детач-spawn + fired+=1/lastFireAt (атомарно).

    Lock захватывается ПЕРВЫМ: чужой свежий lock (параллельный сторож уже
    стреляет) -> строка "wait:lock-busy" БЕЗ spawn и БЕЗ записи конфига
    (fired не меняется) — иначе два процесса пойдут в одну сессию, а
    счётчик разъедется. Успех -> обновлённый конфиг (dict).
    """
    cwd = cfg.get("cwd") or os.getcwd()
    log_path = os.path.join(cwd, *LOG_DIR_PARTS, LOG_NAME)
    if not acquire_lock(lock_path):
        return "wait:lock-busy"
    try:
        cmd = build_spawn_command(cfg)
        spawn_detached(cmd, cwd, log_path)
        fresh = read_config(config_path)
        if fresh is None:
            fresh = dict(cfg)
        fresh["fired"] = int(fresh.get("fired", 0)) + 1
        fresh["lastFireAt"] = int(now_ms)
        write_json_atomic(config_path, fresh)
    finally:
        release_lock(lock_path)
    return fresh


def write_status(cwd, now_ms, decision, fired, session_key):
    path = os.path.join(cwd, *LOG_DIR_PARTS, STATUS_NAME)
    write_json_atomic(path, {
        "lastCheckAt": int(now_ms),
        "lastDecision": decision,
        "fired": int(fired),
        "sessionKey": session_key,
    })
    return path


# ------------------------------------------------------------- режимы ----

def check_once(*, config_path=CONFIG_PATH, lock_path=LOCK_PATH,
               state_path=STATE_PATH, arms_path=ARMS_PATH, now_ms=None):
    """Одна итерация проверки. None = нет конфига; иначе строка решения."""
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    cfg = read_config(config_path)
    if cfg is None:
        return None
    session_key = cfg.get("sessionKey", "")
    armed = is_armed(arms_path, session_key)
    quiet = is_quiet(cfg)
    satisfied = stop_satisfied(cfg, cwd=cfg.get("cwd") or os.getcwd())
    decision = decide(read_state(state_path), cfg, now_ms,
                      armed=armed, stop_satisfied=satisfied, quiet=quiet)
    fired = int(cfg.get("fired", 0))
    if decision == "fire":
        cmd = resolve_pi_command(cfg)
        if cmd is None:
            decision = "wait:no-pi"
        else:
            spawn_cfg = dict(cfg)
            spawn_cfg["piCommand"] = cmd
            fired_res = fire(spawn_cfg, now_ms, config_path=config_path,
                             lock_path=lock_path)
            if isinstance(fired_res, str):  # "wait:lock-busy"
                decision = fired_res
            else:
                fired += 1
    cwd = cfg.get("cwd") or os.getcwd()
    write_status(cwd, now_ms, decision, fired, session_key)
    return decision


def cmd_status() -> int:
    cfg = read_config(CONFIG_PATH)
    if cfg is None:
        print("конфиг отсутствует:", CONFIG_PATH)
        print("сторож не взведён; взвод: python scripts/arm_cont_after_reset.py --watchdog")
        return 0
    print("конфиг:", CONFIG_PATH)
    print(json.dumps(cfg, indent=2, ensure_ascii=False))
    cwd = cfg.get("cwd") or os.getcwd()
    st = read_json(os.path.join(cwd, *LOG_DIR_PARTS, STATUS_NAME))
    if st:
        print("последнее решение:", json.dumps(st, ensure_ascii=False))
    else:
        print("решений пока не было")
    return 0


def cmd_once() -> int:
    decision = check_once()
    if decision is None:
        print("нет конфига:", CONFIG_PATH, "— сторож не взведён")
        return 0
    print("решение:", decision)
    return 0


def cmd_loop() -> int:
    log_path = os.path.join(os.getcwd(), *LOG_DIR_PARTS, LOG_NAME)
    none_streak = 0
    disarmed_streak = 0
    while True:
        try:
            decision = check_once()
            if decision is None:
                none_streak += 1
                if none_streak >= LOOP_NONE_EXIT_STREAK:
                    log_line(log_path, f"loop: выход — конфиг {CONFIG_PATH} "
                                       f"отсутствует {none_streak} проверок подряд")
                    print("watchdog: выход, конфиг отсутствует "
                          f"({none_streak} проверок подряд)")
                    return 0
            else:
                none_streak = 0
                if decision == "stop:disarmed":
                    # Гонка на старте: arm-скрипт пишет arms.json ПОСЛЕ
                    # night-watchdog.json — первый тик может увидеть конфиг
                    # без флага. Ждём DISARMED_WAIT_TICKS, потом выходим.
                    disarmed_streak += 1
                    if disarmed_streak >= DISARMED_WAIT_TICKS:
                        log_line(log_path, "loop: выход по стоп-условию "
                                           f"{decision} (ждали {disarmed_streak} тиков)")
                        print("watchdog: выход,", decision)
                        return 0
                    log_line(log_path, f"loop: {decision} — жду взвода "
                                       f"({disarmed_streak}/{DISARMED_WAIT_TICKS})")
                elif decision.startswith("stop:"):
                    disarmed_streak = 0
                    log_line(log_path, f"loop: выход по стоп-условию {decision}")
                    print("watchdog: выход,", decision)
                    return 0
                else:
                    disarmed_streak = 0
        except Exception as exc:  # не ронять цикл
            try:
                log_line(log_path, f"loop error: {exc!r}")
            except Exception:
                pass
        time.sleep(LOOP_INTERVAL_SEC)


def main(argv=None) -> int:
    """Неизвестный флаг/лишний аргумент — понятная ошибка в stdout, rc=2."""
    argv = list(sys.argv[1:] if argv is None else argv)
    known = ("--once", "--loop", "--status")
    unknown = [a for a in argv if a not in known]
    if unknown or len(argv) > 1:
        print("ошибка: неизвестный аргумент или комбинация:",
              " ".join(unknown or argv))
        print("допустимо: --once | --loop | --status (без аргументов = --once)")
        return 2
    if "--status" in argv:
        return cmd_status()
    if "--loop" in argv:
        return cmd_loop()
    return cmd_once()  # --once или без аргументов


if __name__ == "__main__":
    sys.exit(main())
