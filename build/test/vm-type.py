#!/usr/bin/env python3
# Used to drive a headless build/test-vm.sh session (its DIR/monitor.sock).
"""Type text into a QEMU VM via its HMP monitor socket (US layout).
usage: build/test/vm-type.py SOCKET TEXT   (\\n in TEXT presses Enter)
       build/test/vm-type.py SOCKET --key COMBO   (e.g. ctrl-alt-t)"""
import socket, sys, time

SHIFTED = {'{': 'bracket_left', '}': 'bracket_right', '"': 'apostrophe', ':': 'semicolon',
           '_': 'minus', '|': 'backslash', '>': 'dot', '<': 'comma', '$': '4', '&': '7',
           '!': '1', '@': '2', '#': '3', '%': '5', '^': '6', '*': '8', '(': '9', ')': '0',
           '+': 'equal', '?': 'slash', '~': 'grave_accent'}
PLAIN = {' ': 'spc', ',': 'comma', '.': 'dot', '/': 'slash', '-': 'minus', "'": 'apostrophe',
         '=': 'equal', ';': 'semicolon', '[': 'bracket_left', ']': 'bracket_right',
         '\\': 'backslash', '`': 'grave_accent', '\n': 'ret'}

def keyname(c):
    if c.isalpha() and c.isascii():
        return ('shift-' if c.isupper() else '') + c.lower()
    if c.isdigit():
        return c
    if c in PLAIN:
        return PLAIN[c]
    if c in SHIFTED:
        return 'shift-' + SHIFTED[c]
    raise SystemExit(f"cannot type {c!r}")

def send(sock, cmd):
    sock.sendall((cmd + '\n').encode())
    time.sleep(0.06)

s = socket.socket(socket.AF_UNIX)
s.connect(sys.argv[1])
if sys.argv[2] == '--key':
    send(s, 'sendkey ' + sys.argv[3])
else:
    for c in sys.argv[2].replace('\\n', '\n'):
        send(s, 'sendkey ' + keyname(c))
time.sleep(0.5)
s.close()
