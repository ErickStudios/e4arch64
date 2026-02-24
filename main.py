import tkinter as tk
from base import (e4arch64_arch, e4arch64_base, e4arch64_bus_entry, e4arch64_bus_info)

# Cargar programa
fd_file = open("e4efi.fd", "rb").read()
machine = e4arch64_arch(bytearray(0xFFFFF))

screen_on = False

def primary_screen_basic_send(cmd: int):
    if cmd == 0: screen_on = True

# pantalla base
machine.buses.append(
    e4arch64_bus_entry(
        e4arch64_bus_info(
            device=8,           # pantallas
            func=0,             # pantalla primaria
            offset=0            # comandos basicos
        ),
        BusWriteFunc=primary_screen_basic_send,
        BusReadFunc=None
    )
)

machine.mem[0:len(fd_file)] = fd_file[0:len(fd_file)]

root = tk.Tk()
root.title("e4arch64 Simulator")

msg_display_not = "Guest has not initialized the display (yet.)"

# Área de texto para mostrar VMEM
vmem_widget = tk.Text(root, width=80, height=25, font=("Consolas", 12), background="black",fg="white")
vmem_widget.pack()

def draw_vmem():
    # Dirección base de video
    base = 0xB8000
    chars = []
    for row in range(25):
        line = ""
        for col in range(80):
            offset = base + (row * 80 + col) * 2
            ch = machine.mem[offset]
            if ch == 0:
                line += " "  # espacio si no hay carácter
            else:
                line += chr(ch)
        chars.append(line)
    # Actualizar widget
    vmem_widget.delete("1.0", tk.END)
    if screen_on == True: vmem_widget.insert(tk.END, "\n".join(chars))
    else: vmem_widget.insert(tk.END, msg_display_not)

def step_machine():
    e4arch64_base.instrexc(machine, machine.rip)
    draw_vmem()
    root.after(50, step_machine)  # refresco cada 50 ms

step_machine()
root.mainloop()
exit(0)