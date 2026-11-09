# Fix vrunner.bat: call ovm's own oscript.exe instead of PATH resolution.
import sys

p = r"C:\Users\r.edokov\AppData\Local\ovm\2.0.0\bin\vrunner.bat"
new_call = r'@call "C:\Users\r.edokov\AppData\Local\ovm\2.0.0\bin\oscript.exe" '
s = open(p, encoding="utf-8").read()
if "@call oscript " in s:
    s = s.replace("@call oscript ", new_call)
    open(p, "w", encoding="utf-8").write(s)
    print("PATCHED")
else:
    print("ALREADY" if new_call in s else "PATTERN NOT FOUND")
print(s.strip())
