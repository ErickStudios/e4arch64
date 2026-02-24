Opr.Move        Ax,5
Opr.Move        Vx,4
Logic.Compare   Vx,Ax
Code.JumpLess  IsLess

Code.Call       End

IsLess:
    Opr.Move    Ax,1
End: