; ============================================================
;#PRAGMA TITLE "E4Efi for Erick4004 x64 arch personal computers"
;
; firmware para la computadora personal que use el chip e4arch_64
; revision >0.4

; ============================================================
; Configurar el ensamblador
; ............................................................

; configurar
strict              AllowStructs=true   ; permite estructuras
strict              EnableLetPlugin=true    ; activar la palabra clave let

; logico
PutCodeIn           0000h           ; poner el codigo en memoria base

; ============================================================
; Macros
; ............................................................

; Puertos generales
Commander   equ     00h             ; puerto de comandos
FanPort     equ     01h             ; puerto del ventilador
Screen      equ     02h             ; puerto de pantalla
DiskEta     equ     03h             ; puerto de disco
BusConfig   equ     04h             ; puerto de configuracion del bus
BusInteract equ     05h             ; puerto para interactuar con el bus

; Comandos de 0h
CmdOn       equ     01h             ; comando general para encender algo
CmdPwFan    equ     CmdOn           ; comando para encender ventilador
CmdBusOn    equ     CmdOn           ; encender bus
CmdGsFan    equ     02h             ; para obtener estado del ventilador
CmdBusSet   equ     03h             ; comando para setear la accion que se realizara en el bus

; Ventilador
FanErr      equ     00h             ; error de ventilador

; Buses
AudioDev    equ     AC09h           ; bus de audio
TimerIdt    equ     BAC2h           ; bus de timer de idt
TimerMsSet  equ     BAC3h           ; bus de timer de idt en ms

; ============================================================
; Estructuras
; ............................................................

struct Hdr
    let uint32  revision            ; revision
    let uint32  version             ; version
    let uint32  api_ver             ; version de api
    let uint32  vendorptr           ; puntero al vendor
endstruct

struct SystemTable
endstruct

Logic.Compare   Ax,Ax               ; siempre cierto
Code.JumpEqual  start_ring0         ; iniciar ring 0

; ============================================================
; Datos
; ............................................................

datas.counter:
    _unnamed_decl   uint32  00000000h

let Hdr E4EfiTable          ; tabla

; ============================================================
; Codigo
; ............................................................

; tiene que seguir al principio la misma rutina que el firmware
; basico pero tambien configura sus propias cosas

start_ring0:
    ; Configurar registros
    Opr.Move        Ax,0            ; el registro
    Opr.Move        Dx,Ax           ; ....
    Opr.Move        Vx,Ax           ; ....
    Opr.Move        Cx,Ax           ; ....
    Opr.Move        Sx,Ax           ; ....

CH0:
    ; encender ventilador
    Opr.Move        Dx,Commander    ; dx por que? por que se usa como destino no solo en memoria si no en io
    Opr.Move        Sx,CmdPwFan     ; sx por que? por que se usa como fuente no solo en memoria si no en io
    Devices.Out     Dx,Sx           ; COMMANDER(0h).Action = PowerOnFan(1->01h)
    Opr.Move        Dx,FanPort      ; fan
    Opr.Move        Sx,0            ; el dato es opcional
    Devices.Out     Dx,Sx           ; COMMANDER(0h).Action = PowerOnFan(1->01h)

    ; revisar si el ventilador esta encendido
    Opr.Move        Dx,Commander    ; puerto de comandos genericos de cualquier io
    Opr.Move        Sx,CmdGsFan     ; en ventilador es para obtener el estado
    Devices.Out     Dx,Sx           ; mandar
    Opr.Move        Sx,FanPort      ; ventilador
    Devices.In      Dx,Sx           ; obtener estado
    Opr.Move        Ax,FanErr       ; estado=0 = error

    ; si hay error y no esta encendido
    Logic.Compare   Dx,Ax           ; si es igual
    Code.JumpEqual  FatalError      ; saltar a error de ventilador
CH1:
    Opr.Move        Vx,00h          ; ring = 0, segment = 0
    Stack.Put       Ax,4            ; poner ax
    Logic.Load      Ax              ; obtiene las bandera
    Opr.Or          Ax,1            ; setear PE=1
    Logic.Packet    Ax              ; guardar las flags
    ; POR AQUI NO SE PUEDE INSERTAR NINGUNA INSTRUCCION YA QUE CUALQUIER INSTRUCCION CAUSARA
    ; UN FAULT YA QUE EL CONTEXTO ESTA EN ESTADO INCONSISTENTE Y NO SABE LA MAQUINA DONDE ESTA
    Logic.Switch    Vx,protected_entry ; nivel de privilegios = 0, segmento = 0
protected_entry:
    Logic.ISet      itable          ; esto no hace nada ni causa estados inestables
    Opr.Move        Vx,0            ; ring 0
    Logic.Set       table           ; aqui entra el procesador en otro estado inestable
    Logic.Switch    Vx,table_configured ; recarga el contexto
table_configured:
    ; saltar a codigo de usuario
    Opr.Move        Vx,02h          ; entrada 2
    Opr.Shl         Vx,32           ; shiftear
    Opr.Or          Vx,start_ring3  ; el anillo 3
    Logic.Switch    Vx,0            ; el segundo parametro cuando no es estado inestable es inservible solo se requiere el primero
; tabla de entrada
table:
    _unnamed_decl   uint32  3
    _unnamed_decl   uint32  table.entrys
; tabla de entradas
table.entrys:
    ; null descriptor
    _unnamed_decl   bytes   00h
    _unnamed_decl   uint32  00000000h
    _unnamed_decl   uint32  00000000h
    ; ring0 descriptor
    _unnamed_decl   bytes   0Dh
    _unnamed_decl   uint32  start_ring0
    _unnamed_decl   uint32  (end_ring0-start_ring0)
    ; ring3 descriptor
    _unnamed_decl   bytes   06h
    _unnamed_decl   uint32  start_ring3
    _unnamed_decl   uint32  (end_ring3-start_ring3)
; tabla de interrupciones
itable:
    _unnamed_decl   uint32  1
    _unnamed_decl   uint32  itable.entrys
; entradas de interrupciones
itable.entrys:
    _unnamed_decl   uint32  int0h
    _unnamed_decl   bytes   01h     ; selector que usa (CS.E=01h)
int0h:
    Logic.Iret
update_fn:
    ; guardar registros
    Stack.Put       Ax,8
    Stack.Put       Dx,8
    Stack.Put       Vx,8
    Stack.Put       Cx,8
    Stack.Put       Sx,8

    Opr.Move            Sx,datas.counter
    Mem.Get             1,Dx,Sx
    Opr.Add             Dx,1
    Mem.Move            Sx,Dx,1

    ; cargar registros
    Stack.Get       Sx,8
    Stack.Put       Cx,8
    Stack.Put       Vx,8
    Stack.Put       Dx,8
    Stack.Put       Ax,8
    Logic.Iret
end_ring0:
start_ring3:
BC0:
BC0.BusPowerOn:
    ; encender el manejador de buses
    Opr.Move        Dx,Commander    ; comandos
    Opr.Move        Sx,CmdBusOn     ; comando Bus Power On
    Devices.Out     Dx,Sx           ; mandar comando

    ; encenderlo
    Opr.Move        Dx,BusConfig    ; bus
    Opr.Move        Sx,00h          ; 00h=ignora cualquier comando que se le ponga
    Devices.Out     Dx,Sx           ; encender bus
BusSetted:
BusSetted.SchedulerConfig:
    ; mandar comando para setear bus
    Opr.Move        Dx,Commander    ; configuracion de bus
    Opr.Move        Sx,CmdBusSet    ; setear bus
    Devices.Out     Dx,Sx           ; setear
    Opr.Move        Dx,BusConfig    ; configuracion de bus
    Opr.Move        Sx,TimerMsSet   ; setear bus
    Devices.Out     Dx,Sx           ; setear

    ; el timer
    Opr.Move        Dx,BusInteract  ; interactuar con el bus
    Opr.Move        Sx,50           ; 50 milisegundos
    Devices.Out     Dx,Sx           ; setear funcion de timer
    
    ; mandar comando para setear bus
    Opr.Move        Dx,Commander    ; configuracion de bus
    Opr.Move        Sx,CmdBusSet    ; setear bus
    Devices.Out     Dx,Sx           ; setear
    Opr.Move        Dx,BusConfig    ; configuracion de bus
    Opr.Move        Sx,TimerIdt     ; setear bus
    Devices.Out     Dx,Sx           ; setear

    ; el timer
    Opr.Move        Dx,BusInteract  ; interactuar con el bus
    Opr.Move        Sx,update_fn    ; el actualizador
    Devices.Out     Dx,Sx           ; setear funcion de timer
end_ring3:
FatalError: