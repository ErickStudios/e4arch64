PutCodeIn       0000h

start_ring0:
    Opr.Move    Vx,00h  ; ring = 0, segment = 0
    Stack.Put   Ax,4    ; poner ax
    Logic.Load  Ax      ; obtiene las bandera
    Opr.Or  Ax,1    ; setear PE=1
    Logic.Packet Ax      ; guardar las flags
    ; POR AQUI NO SE PUEDE INSERTAR NINGUNA INSTRUCCION YA QUE CUALQUIER INSTRUCCION CAUSARA
    ; UN FAULT YA QUE EL CONTEXTO ESTA EN ESTADO INCONSISTENTE Y NO SABE LA MAQUINA DONDE ESTA
    Logic.Switch Vx,protected_entry ; nivel de privilegios = 0, segmento = 0

protected_entry:
    Logic.ISet  itable              ; esto no hace nada ni causa estados inestables
    Opr.Move    Vx,0                ; ring 0
    Logic.Set   table               ; aqui entra el procesador en otro estado inestable
    Logic.Switch Vx,table_configured ; recarga el contexto
table_configured:
    ; saltar a codigo de usuario
    Opr.Move    Vx,02h              ; entrada 2
    Opr.Shl     Vx,32               ; shiftear
    Opr.Or      Vx,start_ring3      ; el anillo 3
    Logic.Switch Vx,0               ; el segundo parametro cuando no es estado inestable es inservible solo se requiere el primero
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
    _unnamed_decl   bytes   01h         ; selector que usa (CS.E=01h)
int0h:
    Logic.Load      Ax
    Logic.Packet    Ax
    Logic.Iret
end_ring0:
start_ring3:
    Logic.Int       0
    Logic.Dbg       Ax
    Logic.Load      Ax
    Logic.Packet    Ax
    Logic.Dbg       Ax
end_ring3: