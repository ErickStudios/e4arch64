// Cada entrada define permisos o capacidades
struct PeEntry {
    unsigned char Permission;       // máscara de bits 0bEISA (
                                    // A=AllowPriviligedInstrs, 
                                    // S=SegmentProtection, 
                                    // I=AllowSystemInts
                                    // E=ExecutionOutOfRangeAllowed
                                    // )
    unsigned int  Segment;          // segmento
    unsigned int  Size;             // tamaño
};
// La tabla es un conjunto de entradas
struct PeTable {
    unsigned int    entry_count;    // la cantidad de entrada
    struct PeEntry*  entries;       // tamaño configurable
};