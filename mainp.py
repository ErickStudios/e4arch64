from base import (e4arch64_arch, e4arch64_base)

fd_file = open("e4efi.fd", "rb").read()
machine = e4arch64_arch(bytearray(0xFFFFF))

while True: e4arch64_base.instrexc(machine, machine.rip)