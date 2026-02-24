from typing import Self
from threading import Thread
import time
from dataclasses import dataclass
from typing import Callable

# mover
def op_mov(r1_value, r2_or_val): return r2_or_val
# añadir
def op_add(r1_value, r2_or_val): return r1_value + r2_or_val
# substraer
def op_sub(r1_value, r2_or_val): return r1_value - r2_or_val
# dividir
def op_div(r1_value, r2_or_val): return r1_value // r2_or_val
# multiplicar
def op_mul(r1_value, r2_or_val): return r1_value * r2_or_val
# y
def op_and(r1_value, r2_or_val): return r1_value & r2_or_val
# o
def op_or(r1_value, r2_or_val): return r1_value | r2_or_val
# xor
def op_xor(r1_value, r2_or_val): return r1_value ^ r2_or_val
# shl
def op_shl(r1_value, r2_or_val): return r1_value << r2_or_val
# shr
def op_shr(r1_value, r2_or_val): return r1_value >> r2_or_val
# poner en el stack algo
def stack_put(cpu, reg_id:int, size:int=8):
    if cpu.sp - size < 0:
        cpu.fault("Stack Overflow")
    value = cpu.regs[reg_id]
    bytes_val = value.to_bytes(size, "big", signed=True)
    cpu.mem[cpu.sp:cpu.sp+size] = bytes_val
    cpu.sp -= size
# obtener del stack algo
def stack_get(cpu, reg_id:int, size:int=8):
    cpu.sp += size
    bytes_val = cpu.mem[cpu.sp:cpu.sp+size]
    cpu.regs[reg_id] = int.from_bytes(bytes_val, "big", signed=True)
# la clase de informacion de un bus
# 0xDDDDFFOO
@dataclass
class e4arch64_bus_info:
    device: int
    func: int
    offset: int
    # decodificar
    def decode(self) -> int:
        # Convertimos cada campo a bytes y los concatenamos
        b = self.device.to_bytes(2, byteorder="big") \
            + self.func.to_bytes(1, byteorder="big") \
            + self.offset.to_bytes(1, byteorder="big")
        return int.from_bytes(b, byteorder="big")
# la clase de un bus
class e4arch64_bus_entry:
    def __init__(self, BusInfo: e4arch64_bus_info, BusWriteFunc:Callable[[int], None], BusReadFunc:Callable[[], int]):
        self.BusInfo = BusInfo
        self.BusWriteFunc = BusWriteFunc
        self.BusReadFunc = BusReadFunc
# la clase de la arquitectura
class e4arch64_arch:
    def __init__(self, mem:bytearray):
        self.mem = mem + bytearray(4096)
        self.rip = 0
        self.sp = len(self.mem)
        self.regs = [0] * 6 # vx/ax/cx/sx/dx/
        self.command_send = 0
        self.dont_change_pe = False
        self.bus_powered = False
        self.bus_mode = None
        self.timer_interval_ms = None
        self.timer_vector = None
        self.timer_counter = 0
        self.buses:list[e4arch64_bus_entry] = [] # buses
        self.context = 0x0 # contexto de ejecucion 0x(EEEE)(OOOOOOOO) (O=Offset,E=(EntryOfGdt))
                           # edit self.context && self.pe_enable == 0 => fault
        self.table_ptr = 0x0 # puntero a la tabla
        self.idt_ptr   = 0x0 # puntero al idt
        self.actual_entry_index = 0x0 # contexto de ejecucion actual
        self.pe_enable = 0
        self.pe_inestable = False
        self.flags = {
            "Equal":    False,
            "zero":     False,
            "Less":     False,
            "Greater":  False,
            "Carry":    False,
            "Protected": False
        }
        self.ops:dict[str, tuple[int,function]] = {
            "mov": (0x01, op_mov),
            "add": (0x02, op_add),
            "sub": (0x03, op_sub),
            "div": (0x04, op_div),
            "mul": (0x05, op_mul),
            "and": (0x06, op_and),
            "or": (0x07, op_or),
            "xor": (0x08, op_xor),
            "shl": (0x09, op_shl),
            "shr": (0x0A, op_shr)
        }
        self.int_atention = Thread(target=self.__irq_attention__)
        self.int_atention.start()
    def get_petable_entry(self, index) -> tuple[int, int, int]:
        number_of_entrys = int.from_bytes(self.mem[self.table_ptr:self.table_ptr+4], "big")
        size_of_entry = 9
        entrys_ptr = int.from_bytes(self.mem[self.table_ptr+4:self.table_ptr+8], "big")
        entrys = self.mem[entrys_ptr:entrys_ptr+(number_of_entrys*size_of_entry)]

        start = index * size_of_entry
        end = start + size_of_entry
        entry_bytes = entrys[start:end]

        flags = entry_bytes[0]
        addr = int.from_bytes(entry_bytes[1:5], "big")
        selector = int.from_bytes(entry_bytes[5:9], "big")

        return flags, addr, selector
    def idt_call(self, index):
        number_of_entrys = int.from_bytes(self.mem[self.idt_ptr:self.idt_ptr+4], "big")
        size_of_entry = 5
        entrys_ptr = int.from_bytes(self.mem[self.idt_ptr+4:self.idt_ptr+8], "big")
        entrys = self.mem[entrys_ptr:entrys_ptr+(number_of_entrys*size_of_entry)]

        start = index * size_of_entry
        end = start + size_of_entry
        print(start, end)
        entry_bytes = entrys[start:end]
        a = self.regs[0]
        self.regs[0] = self.rip
        stack_put(self, 0, 8)
        self.regs[0] = self.actual_entry_index
        stack_put(self, 0, 8)
        self.regs[0] = a
        addr = int.from_bytes(entry_bytes[0:4], "big")
        selector = entry_bytes[4]
        self.actual_entry_index = selector
        self.rip = addr
    def __irq_attention__(self):
        while True:
            if self.pe_enable == 1: 
                time.sleep(0.001)
    def in_port(self, port: int):
        if (port == 1):
            if self.command_send == 2:
                return 1
        elif (port == 5):
            if self.command_send == 3: 
                for bus in self.buses:
                    if bus.BusInfo.decode() == self.bus_mode: return bus.BusReadFunc()
        return 0
    def out_port(self, port:int, data:int):
        AllowPrivInstrs = True
        SegmentProtection = False
        AllowSystemInts = True
        ExecOutOfRange = True

        if self.pe_enable and (not self.table_ptr == 0) and (not self.actual_entry_index == 0):
            entry = self.get_petable_entry(self.actual_entry_index)
            Permission = entry[0]

            AllowPrivInstrs   = bool(Permission & 0b0001)  # A
            SegmentProtection = bool(Permission & 0b0010)  # S
            AllowSystemInts   = bool(Permission & 0b0100)  # I
            ExecOutOfRange    = bool(Permission & 0b1000)  # E

        if (port == 0): self.command_send = data
        elif (port == 1):
            if self.command_send == 1:
                self.fan_powered = True
        elif port == 4:  # BusConfig
            if self.command_send == 1:  # CmdBusOn
                print("turning on the bus")
                self.bus_powered = True

            elif self.command_send == 3:  # CmdBusSet
                print("set bus", data)
                self.bus_mode = data

        elif port == 5:  # BusInteract
            if not self.bus_powered:
                return

            if self.bus_mode == 0xBAC3:
                if self.command_send == 3:
                    print("timer interval ms =",data)
                    self.timer_interval_ms = data

            elif self.bus_mode == 0xBAC2:
                if self.command_send == 3:
                    print("timer vector =", data)
                    self.timer_vector = data
            
            else:
                if self.command_send == 3: 
                    for bus in self.buses:
                        if bus.BusInfo.decode() == self.bus_mode:
                            bus.BusWriteFunc(data)
                            break
    def fault(self, type:str=None): 
        print("===========================")
        print("Fault EXCEPTION")
        print("===========================")
        print("\033[32mexception:\033[34m", "Generic Fault" if not type else type, "\033[0m")
        print("\033[32mip:\033[34m", self.rip, "\033[0m")

        AllowPrivInstrs = True
        SegmentProtection = False
        AllowSystemInts = True
        ExecOutOfRange = True

        if self.pe_enable and (not self.table_ptr == 0) and (not self.actual_entry_index == 0):
            entry = self.get_petable_entry(self.actual_entry_index)
            Permission = entry[0]

            AllowPrivInstrs   = bool(Permission & 0b0001)  # A
            SegmentProtection = bool(Permission & 0b0010)  # S
            AllowSystemInts   = bool(Permission & 0b0100)  # I
            ExecOutOfRange    = bool(Permission & 0b1000)  # E

        print(
            "Permission:[ \n",
            f" \033[32mAllowPrivInstrs: \033[34m{str(AllowPrivInstrs)},\n",
            f" \033[32mSegmentProtection: \033[34m{str(SegmentProtection)},\n",
            f" \033[32mAllowSystemInts: \033[34m{str(AllowSystemInts)},\n",
            f" \033[32mExecOutOfRange: \033[34m{str(ExecOutOfRange)},\n",
            f" \033[32mCurrentGdtEntryPorfile: \033[34m{str(self.actual_entry_index)}\n",
            "\033[0m]"
            )
        exit(0)
    def iret(self):
        # guardar r0 temporal
        a = self.regs[0]

        # sacar selector anterior
        stack_get(self, 0, 8)
        prev_selector = self.regs[0]

        # sacar rip anterior
        stack_get(self, 0, 8)
        prev_rip = self.regs[0]

        # restaurar r0
        self.regs[0] = a

        # restaurar contexto
        self.actual_entry_index = prev_selector
        self.rip = prev_rip
    def bus_placeholder_in(self, port: int): return 0
    def bus_placeholder_out(self, port: int, data: int): pass
# la clase base
class e4arch64_base:
    @staticmethod
    def instrlen(machine:e4arch64_arch, paralel_rip:int) -> int:
        # instruccion
        instr = machine.mem[paralel_rip]
        # ip paralelo
        paralele_off = 1
        # opcodes
        opcodes_ops = [code for (code, func) in machine.ops.values()]

        # Opr.X
        if instr in opcodes_ops:
            # el operador
            result = (machine.mem[paralel_rip + paralele_off] & 0b11000000) >> 6
           
            # Opr.X rN,rN
            if result == 0b01: 
                return 2
            # Opr.X rN,size=size8_t,inm(n=size)
            elif result == 0b10: 
                return 3 + machine.mem[paralel_rip + 2]
        # Stack.Put rN,size8_t
        elif instr == 0x0B: 
            return 3
        # Stack.Get rN,size8_t
        elif instr == 0x0C: 
            return 3
        # Code.Call
        elif instr in [0x0D, 0x0F, 0x10, 0x11, 0x12]:  
            return 2 + machine.mem[paralel_rip + 1]
        # Code.Ret
        elif instr == 0x0E:
            return 1
        # Logic.Compare
        elif instr == 0x13: 
            return 2
        # Device.In / Device.Out
        elif instr in [0x14, 0x15]:
            return 2
        # Logic.Load / Logic.Packet
        elif instr in [0x16, 0x17]:
            return 2
        # Logic.Switch
        elif instr == 0x18:
            return 3 + machine.mem[paralel_rip + 2]
        # Logic.Set
        elif instr == 0x19:
            return 2 + machine.mem[paralel_rip + 1]
        # Logic.StackS
        elif instr == 0x20:
            return 2
        # Logic.Dbg
        elif instr == 0x21:
            return 2
        # Mem.Move
        elif instr == 0x22:
            return 4
        # Logic.Iret
        elif instr == 0x23:
            return 1
        # Logic.Iset
        elif instr == 0x24:
            return 2 + machine.mem[paralel_rip + 1]
        # Logic.Int
        elif instr == 0x25:
            return 2
        # Mem.Get
        elif instr == 0x26:
            return 3
        # Code.Creg
        elif instr == 0x27:
            return 2
        return 0
    @staticmethod
    def instrexc(machine: e4arch64_arch, paralel_ripa:int):
        paralel_rip = paralel_ripa

        AllowPrivInstrs = True
        SegmentProtection = False
        AllowSystemInts = True
        ExecOutOfRange = True

        if machine.pe_enable and (not machine.table_ptr == 0) and (not machine.actual_entry_index == 0):
            entry = machine.get_petable_entry(machine.actual_entry_index)
            Permission = entry[0]

            AllowPrivInstrs   = bool(Permission & 0b0001)  # A
            SegmentProtection = bool(Permission & 0b0010)  # S
            AllowSystemInts   = bool(Permission & 0b0100)  # I
            ExecOutOfRange    = bool(Permission & 0b1000)  # E

            if not ExecOutOfRange:
                if not (paralel_rip >= entry[1] and paralel_rip <= entry[1] + entry[2]):
                    machine.fault()

        machine.rip += e4arch64_base.instrlen(machine, paralel_rip)
        # la instruccion
        instr = machine.mem[paralel_rip]
        # para evitar desastres futuros con instrucciones de segmento
        if (not instr == 0x18) and machine.pe_inestable: machine.fault()
        # Opr.X
        for name, (code, func) in machine.ops.items():
            if instr == code:
                x = machine.mem[paralel_rip + 1]
                mode   = (x >> 6) & 0b11      # bits 7-6 → modo
                dest   = (x >> 3) & 0b111     # bits 5-3 → registro destino
                source = x & 0b111            # bits 2-0 → registro fuente

                # Opr.X rN,rN
                if mode == 0b01: 
                    machine.regs[dest] = func(machine.regs[dest], machine.regs[source])
                # Opr.X rN,size=size8_t,inm(n=size)
                elif mode == 0b10: 
                    machine.regs[dest] = func(machine.regs[dest], int.from_bytes((machine.mem[paralel_rip + 3:(paralel_rip + 3)+(machine.mem[paralel_rip + 2])]), "big"))
        # Stack.X
        if instr in range(0x0B, 0x0D):
            # Stack.Put rN,size8_t
            if instr == 0x0B:
                stack_put(machine, machine.mem[paralel_rip + 1], machine.mem[paralel_rip + 2])
            # Stack.Get rN,size8_t
            elif instr == 0x0C: 
                stack_get(machine, machine.mem[paralel_rip + 1], machine.mem[paralel_rip + 2])
        # Code.Call
        elif instr == 0x0D:
            size = machine.mem[paralel_rip+1]
            addr = int.from_bytes(machine.mem[paralel_rip+2:paralel_rip+2+size], "big")
            # guardar retorno en stack
            a = machine.regs[0]
            machine.regs[0] = machine.rip
            stack_put(machine, 0, 8)  # por ejemplo Vx como return pointer
            machine.regs[0] = a
            machine.rip = addr
        # Code.Ret
        elif instr == 0x0E:  
            a = machine.regs[0]
            stack_get(machine, 0, 8)  # recuperar return pointer
            machine.rip = machine.regs[0]
            machine.regs[0] = a
        # Code.JumpEqual
        elif instr == 0x0F:
            if machine.flags["Equal"]:
                size = machine.mem[paralel_rip+1]
                addr = int.from_bytes(machine.mem[paralel_rip+2:paralel_rip+2+size], "big")
                # guardar retorno en stack
                machine.rip = addr
        # Code.JumpLess
        elif instr == 0x10:
            if machine.flags["Less"]:
                size = machine.mem[paralel_rip+1]
                addr = int.from_bytes(machine.mem[paralel_rip+2:paralel_rip+2+size], "big")
                # guardar retorno en stack
                machine.rip = addr
        # Code.JumpGreater
        elif instr == 0x11:
            if machine.flags["Greater"]:
                size = machine.mem[paralel_rip+1]
                addr = int.from_bytes(machine.mem[paralel_rip+2:paralel_rip+2+size], "big")
                # guardar retorno en stack
                machine.rip = addr
        # Code.JumpCarry
        elif instr == 0x12:
            if machine.flags["Carry"]:
                size = machine.mem[paralel_rip+1]
                addr = int.from_bytes(machine.mem[paralel_rip+2:paralel_rip+2+size], "big")
                # guardar retorno en stack
                machine.rip = addr
        # Logic.Compare
        elif instr == 0x13:
            x = machine.mem[paralel_rip + 1]
            dest   = (x >> 3) & 0b111
            source = x & 0b111

            val1 = machine.regs[dest]
            val2 = machine.regs[source]

            machine.flags["Equal"]   = (val1 == val2)
            machine.flags["zero"]    = ((val1 - val2) == 0)
            machine.flags["Less"]    = (val1 < val2)
            machine.flags["Greater"] = (val1 > val2)

            # Carry: útil si quieres detectar underflow/overflow en resta
            machine.flags["Carry"]   = (val1 - val2 < 0)
        # Device.In
        elif instr == 0x14:
            x = machine.mem[paralel_rip + 1]
            dest   = (x >> 3) & 0b111
            source = x & 0b111
            port_id = machine.regs[source]
            # leer del dispositivo simulado
            machine.regs[dest] = machine.in_port(port_id)
        # Device.Out
        elif instr == 0x15:
            x = machine.mem[paralel_rip + 1]
            dest   = (x >> 3) & 0b111
            source = x & 0b111
            port_id = machine.regs[dest]
            value   = machine.regs[source]
            # escribir en el dispositivo simulado
            machine.out_port(port_id, value)
        # Logic.Load rN
        elif instr == 0x16:
            # 00EZLGCP
            value = int(machine.flags["Equal"])
            value = (value << 1) | int(machine.flags["zero"])
            value = (value << 1) | int(machine.flags["Less"])
            value = (value << 1) | int(machine.flags["Greater"])
            value = (value << 1) | int(machine.flags["Carry"])
            value = (value << 1) | int(machine.pe_enable)
            machine.regs[machine.mem[paralel_rip + 1]] = value
        # Logic.Packet rN
        elif instr == 0x17:
            if not AllowPrivInstrs: machine.fault()
            reg_id = machine.mem[paralel_rip + 1]
            value = machine.regs[reg_id]

            # Desempaquetar bit a bit en orden inverso
            old_protected = machine.flags["Protected"]
            new_protected = bool(value & 1)
            machine.flags["Protected"] = new_protected

            if not old_protected and new_protected:
                # Entrada a protegido
                if not machine.pe_enable:
                    machine.pe_inestable = True

            elif old_protected and not new_protected:
                # Salida de protegido
                if machine.pe_enable:
                    machine.pe_enable = False
                    machine.pe_inestable = False
                    machine.context = 0
                    machine.table_ptr = 0

            value >>= 1
            machine.flags["Carry"] = bool(value & 1)
            value >>= 1
            machine.flags["Greater"] = bool(value & 1)
            value >>= 1
            machine.flags["Less"] = bool(value & 1)
            value >>= 1
            machine.flags["zero"] = bool(value & 1)
            value >>= 1
            machine.flags["Equal"] = bool(value & 1)
        # Logic.Switch
        elif instr == 0x18:
            if not AllowPrivInstrs: machine.fault()

            reg_new_ctx = machine.regs[machine.mem[paralel_rip + 1]]
            size = machine.mem[paralel_rip + 2]
            addr = machine.mem[paralel_rip+3:paralel_rip+3+size]
            machine.context = reg_new_ctx
            if machine.pe_inestable:
                machine.pe_inestable = False
                if (machine.pe_enable == False):
                    if not machine.dont_change_pe: machine.pe_enable = True
                if machine.dont_change_pe:
                    machine.dont_change_pe = False
            else:
                value = reg_new_ctx
                entry = (value >> 32) & 0xFFFF
                label = value & 0xFFFFFFFF
                machine.actual_entry_index = entry
                machine.rip = label
        # Logic.Set
        elif instr == 0x19:
            if not AllowPrivInstrs: machine.fault()

            if machine.pe_enable == 1:
                size_addr = machine.mem[paralel_rip + 1]
                table_addr = int.from_bytes(machine.mem[paralel_rip+2:paralel_rip+2+size_addr], "big")
                machine.table_ptr = table_addr
                if machine.table_ptr == 0: machine.fault()
                machine.pe_inestable = True
            else:
                machine.fault()
        # Logic.StackS
        elif instr == 0x20:
            if not AllowPrivInstrs: machine.fault()

            if machine.pe_enable:
                machine.fault()
            reg = machine.regs[machine.mem[paralel_rip + 1]]
            machine.sp = reg
            machine.dont_change_pe = True
            machine.pe_inestable = True
        # Logic.Dbg
        elif instr == 0x21:
            print(machine.regs[machine.mem[paralel_rip + 1]])
        # Mem.Move
        elif instr == 0x22:
            size = machine.mem[paralel_rip + 3]
            print(machine.regs)
            print(machine.mem[paralel_rip + 1], machine.mem[paralel_rip + 2])
            ram_addr = machine.regs[machine.mem[paralel_rip + 1]]
            write_data = machine.regs[machine.mem[paralel_rip + 2]]
            print(ram_addr, size, write_data)
            if machine.pe_enable and SegmentProtection:
                entry = machine.get_petable_entry(machine.actual_entry_index)
                base = entry[1]
                limit = entry[1] + entry[2]

                if not (ram_addr >= base and ram_addr + size <= limit):
                    machine.fault()
            machine.mem[ram_addr:ram_addr+size] = bytearray(write_data.to_bytes(size, "big"))
        # Logic.Iret
        elif instr == 0x23:
            machine.iret()
        # Logic.Iset
        elif instr == 0x24:
            if not AllowPrivInstrs: machine.fault()
            if machine.pe_enable == 1:
                size_addr = machine.mem[paralel_rip + 1]
                table_addr = int.from_bytes(machine.mem[paralel_rip+2:paralel_rip+2+size_addr], "big")
                machine.idt_ptr = table_addr
                if machine.idt_ptr == 0: machine.fault()
            else:
                machine.fault()
        # Logic.Int
        elif instr == 0x25:
            if not AllowSystemInts: machine.fault()
            machine.idt_call(machine.mem[paralel_rip + 1])
        # Mem.Get
        elif instr == 0x26:
            x = machine.mem[paralel_rip + 2]
            dest   = (x >> 3) & 0b111     # bits 5-3 → registro destino
            source = x & 0b111            # bits 2-0 → registro fuente

            mem_addr = machine.regs[source]
            size = machine.mem[paralel_rip + 1]

            print(mem_addr)
            machine.regs[dest] = int.from_bytes(machine.mem[mem_addr:mem_addr+size], "big")
        # Code.Creg
        elif instr == 0x27:
            addr = machine.regs[machine.mem[paralel_rip+1]]
            # guardar retorno en stack
            machine.rip = addr