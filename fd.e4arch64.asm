; ============================================================
; GUIA:
;
; PUERTOS ESTANDART:
;   00h:    EL COMMAND TO SEND
;   01h:    VENTILADORES
;   02h:    PANTALLA
;   03h:    DISK ETA PIE 

; ============================================================
; DONDE EMPIEZAN LOS VECTORS
PutCodeIn           0000h           ; alli pone el codigo
Code.Call           Reset           ; reseteo

; ============================================================
; VARIABLES DE PUERTO
COMMANDER   equ     00h             ; puerto de comandos
FAN_PORT    equ     01h             ; puerto del ventilador
SCREEN      equ     02h             ; puerto de pantalla
DISK_ETA    equ     03h             ; puerto de disco

; ============================================================
; VARIABLES DEL CONTROL DEL VENTILADOR
FAN_ERR     equ     00h             ; error de ventilador
CMD_PW_FAN  equ     01h             ; comando para encender ventilador
CMD_GS_FAN  equ     02h             ; para obtener estado del ventilador

; ============================================================
; VARIABLES DE TIEMPO DE EJECUCION
BUFFER_BS   fill    512             ; llenar 512 bytes

; ============================================================
; RESETEO DE LA PC
Reset:
    Opr.Move        Ax,0            ; el registro
    Opr.Move        Dx,Ax           ; ....
    Opr.Move        Vx,Ax           ; ....
    Opr.Move        Cx,Ax           ; ....
    Opr.Move        Sx,Ax           ; ....
CH0:
    Opr.Move        Dx,COMMANDER    ; dx por que? por que se usa como destino no solo en memoria si no en io
    Opr.Move        Sx,CMD_PW_FAN   ; sx por que? por que se usa como fuente no solo en memoria si no en io
    Devices.Out     Dx,Sx           ; COMMANDER(0h).Action = PowerOnFan(1->01h)
    Opr.Move        Dx,FAN_PORT     ; fan
    Opr.Move        Sx,0            ; el dato es opcional
    Devices.Out     Dx,Sx           ; COMMANDER(0h).Action = PowerOnFan(1->01h)
    Opr.Move        Dx,COMMANDER    ; puerto de comandos genericos de cualquier io
    Opr.Move        Sx,CMD_GS_FAN   ; en ventilador es para obtener el estado
    Devices.Out     Dx,Sx           ; mandar
    Opr.Move        Sx,FAN_PORT     ; ventilador
    Devices.In      Dx,Sx           ; obtener estado
    Opr.Move        Ax,FAN_ERR      ; estado=0 = error
    Logic.Compare   Dx,Ax           ; si es igual
    Code.JumpEqual  FAN_ERROR       ; saltar a error de ventilador
CH1:
    Opr.Move        Ax,INTERNAL_STACK ; el stack
    Opr.Move        Dx,00h          ; el posicion
    Logic.StackS    Ax              ; setear stack
    Logic.Switch    Dx,CH2          ; stack seteador
CH2:
    Code.Call       VRAM_TEST
; ============================================================
; ERROR DE VENTILADOR
FAN_ERROR:
    Code.Call       FatalError      ; error fatal
; ============================================================
; STACK
INTERNAL_STACK:
    _unnamed_decl   fill            4096
; ============================================================
; PRUEBA DE VRAM
VRAM_TEST:
    Logic.Dbg       Ax
    Opr.Move        Ax,B8000h       ; ram de video
    Opr.Move        Dx,65           ; el caracter 'a'
    Mem.Move        Ax,Dx,1         ; caracter 'a'
; ============================================================
; PANTALLA INICIALIZACION
SCREEN_INIT:

; ============================================================
; TIENE QUE IR SIEMPRE AL FINAL DEL FIRMWARE
FatalError:
; ============================================================
; FINAL
END: