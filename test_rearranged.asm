TEST     START   1000
ALPHA    WORD    5
BETA     WORD    7
RESULT   RESW    1
FLAG     BYTE    X'F1'
FIRST    LDA     ALPHA
         ADD     BETA
         STA     RESULT
         LDA     =C'EOF'
         +LDT    #1000
         &LDA    RESULT
         ADDK    X,5
         CLEAR   A
         JSUB    SUB1
         LTORG
BUF      RESB    4096
SUB1     LDA     =X'05'
         RSUB
         END     FIRST
