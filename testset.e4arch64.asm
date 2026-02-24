Opr.Move            Sx,variable
Mem.Get             1,Dx,Sx
Opr.Add             Dx,2
Mem.Move            Sx,Dx,1
Opr.Move            Sx,variable
Mem.Get             1,Dx,Sx
Logic.Dbg           Dx

variable:
    _unnamed_decl   bytes   5