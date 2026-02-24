import sys
from enum import Enum
from dataclasses import dataclass

class letStandartType(Enum):
    Bytes = 0               # bytes
    Uint32 = 1              # tipo de uint32
@dataclass
class Struct:
    size: int               # tamño
    fields: list[tuple[str, (letStandartType | str)]] # campos = tipo estandar | otra estructura
class Context:
    def __init__(self):
        self.labels = {}    # tabla de símbolos
        self.stack = []     # pila de contexto
        self.rip = 0        # puntero de instrucción
        self.equates = {}   # macros
        self.symbols = {}   # variables
        self.ds_pointer=0   #ds pointer
        self.structs:dict[str, Struct] = {}   # estructuras

bytes_jmp_size = 4

REGISTERS = {
    "Vx": 0b001,
    "Ax": 0b010,
    "Cx": 0b011,
    "Sx": 0b100,
    "Dx": 0b101,
} #vx/ax/cx/di/dx/si

OPS = {
    "opr.move": 0x01,
    "opr.add": 0x02,
    "opr.sub": 0x03,
    "opr.div": 0x04,
    "opr.mul": 0x05,
    "opr.and": 0x06,
    "opr.or":  0x07,
    "opr.xor": 0x08,
    "opr.shl": 0x09,
    "opr.shr": 0x0A
} # Diccionario de operaciones

ctxg = None
def is_hex_with_h(token: str) -> bool:
    # Paso 1: termina en h/H
    if not token.lower().endswith("h"):
        return False
    # Paso 2: quitar la h
    digits = token[:-1]
    if not digits:  # vacío
        return False
    # Paso 3: comprobar caracteres válidos
    valid_chars = "0123456789abcdef"
    for ch in digits.lower():
        if ch not in valid_chars:
            return False
    return True

def OperationWithRegisters(opcode:int, dest:str, source:str) -> list[int]:
    return [opcode, (0b01 << 6) | (REGISTERS[dest] << 3) | REGISTERS[source]]
def OperationWithInm(opcode:int, dest:str, imm:int) -> list[int]:
    imm_bytes = imm.to_bytes((imm.bit_length()+7)//8 or 1, "big")
    return [opcode, (0b10 << 6) | (REGISTERS[dest] << 3), len(imm_bytes)] + list(imm_bytes)
def solve(syntax:str):   
    if syntax.startswith("(") and syntax.endswith(")"):
        exp = syntax[1:-1]
        if '+' in exp:
            syn1, syn2 = exp.split("+")
            return str(int(solve(syn1)) + int(solve(syn2)))
        elif '-' in exp:
            syn1, syn2 = exp.split("-")
            return str(int(solve(syn1)) - int(solve(syn2)))
    if ctxg.equates.get(syntax):
        return ctxg.equates[syntax]
    if syntax in ctxg.labels:
        return str(ctxg.labels[syntax])
    if is_hex_with_h(syntax):
        return str(int(syntax[:-1], 16))
    return syntax
def parse_line(line:str) -> list[int]:
    parts = line.strip().split()
    if not parts:
        return []
    instr = parts[0].lower()
    args = ((("".join(parts[1:])).split(";")[0])).split(",")  # separa argumentos por coma

    # Opr.X
    if instr in OPS:
        # el opcode
        opcode = OPS[instr]
        # Opr.X rN,rN
        if solve(args[1]).isdigit():
            return OperationWithInm(opcode, args[0], int(solve(args[1])))
        # Opr.X rN,size=size8_t,inm(n=size)
        else:
            if args[1] in REGISTERS.keys():
                return OperationWithRegisters(opcode, args[0], solve(args[1]))
            else:
                return OperationWithInm(opcode, args[0], int(solve(args[1])) if solve(args[1]).isdigit() else 0)
    elif instr == "stack.put":
        opcode = 0x0B
        reg = args[0]
        size = int(solve(args[1]))
        return [opcode, REGISTERS[reg], size]
    elif instr == "logic.load":
        return [0x16, REGISTERS[args[0]]]
    elif instr == "logic.packet":
        return [0x17, REGISTERS[args[0]]]
    # Stack.Get rN,size
    elif instr == "stack.get":
        opcode = 0x0C
        reg = args[0]
        size = int(solve(args[1]))
        return [opcode, REGISTERS[reg], size]

    elif instr in [ "code.call", "code.jumpequal", "code.jumpless", "code.jumpgreater"]:
        opcode = 0x0D
        label = args[0]
        addr = 0x0020
        return [opcode, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))

    elif instr == "logic.compare":
        x = (0b01 << 6) | (REGISTERS[args[0]] << 3) | REGISTERS[args[1]]
        return [0x13, x]
    elif instr == "devices.in":
        x = (0b01 << 6) | (REGISTERS[args[0]] << 3) | REGISTERS[args[1]]
        return [0x14, x]
    elif instr == "devices.out":
        x = (0b01 << 6) | (REGISTERS[args[0]] << 3) | REGISTERS[args[1]]
        return [0x15, x]
    elif instr == "logic.switch":
        opcode = 0x0D
        context_new = args[0]
        addr:int = 0x0020
        return [0x18, REGISTERS["Vx"], bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "logic.set":
        opcode = 0x19
        addr:int = 0x0020
        return [0x19, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "logic.stacks":
        return [0x20, REGISTERS[args[0]]]
    elif instr == "logic.dbg":
        return [0x21, REGISTERS[args[0]]]
    elif instr == "mem.move":
        return [0x22, REGISTERS[args[0]] , REGISTERS[args[1]] , int(solve(args[2]))]
    elif instr == "logic.iret":
        return [0x23]
    elif instr == "logic.iset":
        opcode = 0x24
        addr:int = 0x0020
        return [0x24, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "logic.int":
        return [0x25, int(solve(args[0]))]
    elif instr == "let":
        # ejemplo: let x s
        name = parts[1].strip()
        value = parts[2].strip()

        # si 'value' es un equate definido, úsalo
        if value in ctxg.equates:
            ctxg.symbols[name] = ctxg.equates[value]
        # si es otra estructura
        elif name in ctxg.structs:
            struct = ctxg.structs[name]
            index = ctxg.ds_pointer
            add_bytes = []
            fiels = []
            for field in struct.fields:
                fielda = (value + "." + field[0], field[1])
                ctxg.labels[fielda] = ctxg.structs
                if isinstance(field[1], str):
                    pass
                else:
                    if field[1] == letStandartType.Uint32:
                        add_bytes += [0,0,0,0]
                        index += 4

        return add_bytes
    elif instr == "mem.get":
        x = (0b01 << 6) | (REGISTERS[args[1]] << 3) | REGISTERS[args[2]]
        return [0x26, int(solve(args[0])) ,x]
    elif instr == "code.creg":
        return [0x27, REGISTERS[args[0]]]
    return []

def first_pass(lines):
    ctx = Context()
    global ctxg 
    ctxg = ctx
    addr = 0
    in_struct = None
    struct_fields = []

    for line in lines:
        line = line.strip()
        parts = line.split()
        if not parts:
            continue
        # Inicio de struct
        if len(parts) >= 2 and parts[0].lower() == "struct":
            in_struct = parts[1]
            struct_fields = []
            continue

        # Fin de struct
        if parts[0].lower() == "endstruct" and in_struct:
            # Guardar la estructura en el contexto
            ctx.structs[in_struct] = Struct(size=0, fields=struct_fields)
            in_struct = None
            struct_fields = []
            continue

        # Si estamos dentro de un struct, acumular campos
        if in_struct:
            # ejemplo: "let uint32 revision"
            if parts[0].lower() == "let":
                ftype = parts[1].lower()
                if ftype == "uint32":
                    ftype = letStandartType.Uint32
                fname = parts[2]
                struct_fields.append((fname, ftype))
            continue
        elif len(parts) >= 3 and parts[1].lower() == "equ":
            name = parts[0]
            value = solve(parts[2])  # soporta decimal/hex
            ctx.equates[name] = value
        elif len(parts) >= 3 and parts[1].lower() == "bytes":
            name = parts[0]
            values = (((" ".join(parts[2:])).split(";")[0]).strip()).split(" ")
            addr += len(values)
        elif len(parts) >= 3 and parts[1].lower() == "uint32":
            name = parts[0]
            values = (((" ".join(parts[2:])).split(";")[0]).strip()).split(" ")
            addr += len(values) * 4
        elif len(parts) >= 3 and parts[1].lower() == "fill":
            name = parts[0]
            fill = solve(parts[2])
            ctx.symbols[name] = ctx.ds_pointer
            ctx.ds_pointer += int(fill)
            addr += int(fill)
        elif line.endswith(":"):   # es una etiqueta
            ctx.labels[line[:-1]] = addr
        else:
            # calcula longitud de instrucción (simplificado)
            addr += len(parse_line(line))
        ctx.ds_pointer = addr


    return ctx

program_text = open(sys.argv[1], "r").read()
def parse_line_with_context(line, ctx:Context) -> list[int]:
    parts = line.strip().split()
    if not parts:
        return []
    instr = parts[0].lower()
    args = ((("".join(parts[1:])).split(";")[0])).split(",")

    if len(parts) >= 3 and parts[1] == "fill":
        # args[0] es el tamaño a reservar
        size = int(solve(parts[2]))
        return [0] * size   # rellena con ceros en el binario
    elif len(parts) >= 3 and parts[1].lower() == "bytes":
        name = parts[0]
        values = (((" ".join(parts[2:])).split(";")[0]).strip()).split(" ")
        int_list = []
        for s in values:
            try:
                int_list.append(int(solve(s)))
            except ValueError:
                print(f"No se pudo convertir: {s}")
        return int_list
    elif len(parts) >= 3 and parts[1].lower() == "uint32":
        name = parts[0]
        values = (((" ".join(parts[2:])).split(";")[0]).strip()).split(" ")
        int_list = []
        for s in values:
            try:
                int_list += list(int(solve(s)).to_bytes(4, "big"))
            except ValueError:
                            print(f"No se pudo convertir: {s}")
        return int_list
    elif instr == "code.call":
        opcode = 0x0D
        label = args[0]
        addr:int = ctx.labels.get(label, 0)
        return [opcode, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "code.jumpequal":
        opcode = 0x0F
        label = args[0]
        addr:int = ctx.labels.get(label, 0)
        return [opcode, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "code.jumpless":
        opcode = 0x10
        label = args[0]
        addr:int = ctx.labels.get(label, 0)
        return [opcode, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "code.jumpgreater":
        opcode = 0x11
        label = args[0]
        addr:int = ctx.labels.get(label, 0)
        return [opcode, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "code.ret":
        return [0x0E]
    elif instr == "logic.switch":
        opcode = 0x0D
        context_new = args[0]
        label = args[1]
        addr:int = ctx.labels.get(label, 0)
        return [0x18, REGISTERS[context_new], bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "logic.set":
        label = args[0]
        addr:int = ctx.labels.get(label, 0)
        return [0x19, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    elif instr == "logic.iset":
        label = args[0]
        addr:int = ctx.labels.get(label, 0)
        return [0x24, bytes_jmp_size] + list(addr.to_bytes(bytes_jmp_size, "big"))
    # resto igual que tu parse_line...
    return parse_line(line)

context = first_pass(program_text.strip().splitlines())
ctxg = context

program_bytes = []
ctxg.ds_pointer = 0
for line in program_text.strip().splitlines():
    abc = parse_line_with_context(line, context)
    program_bytes += abc
    ctxg.ds_pointer += len(abc)

open(sys.argv[2], "wb").write(bytes(program_bytes))