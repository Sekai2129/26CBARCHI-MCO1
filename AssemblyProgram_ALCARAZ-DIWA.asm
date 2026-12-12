; ============================================================================
; AssemblyProgram_ALCARAZ-DIWA.asm   (NASM, x86-64, Windows calling convention)
;
;   The function taken from the Java Course Flowchart Annotator:
;
;   tally_term_units            <- AnnotatedFlowchartModel.getCountedUnits(year, term)
;
; ============================================================================

section .text
bits 64
default rel


global tally_term_units


; ----------------------------------------------------------------------------
; void tally_term_units(const uint8_t *units,      ; RCX
;                       const uint8_t *credited,   ; RDX  (1 = credited, 0 = regular)
;                       const uint8_t *term,       ; R8
;                       long long n,               ; R9
;                       long long *termTotals);    ; [RBP+32]  (5th argument, on the stack)
;
; For every placed course: add its counted units to its term's total.
; A credited course counts 0 units (CreditedAnnotatedCourse.getCountedUnits()).
; The caller must zero termTotals first. Term numbers must be smaller than
; the size of termTotals.
;
; ----------------------------------------------------------------------------


tally_term_units:

    
    push rbp
    mov rbp, rsp
    add rbp, 16


    mov     r11, [rbp + 32]             ; r11 = termTotals (the 5th argument)
    test    r9, r9                      ; is n == 0 ?
    jz      edith



lorraine:
    dec     r9                          ; i = i - 1

    movzx   r10d, byte [rdx + r9]       ; r10 = credited[i]  (0 or 1)
    dec     r10                         ; this is to achieve (!credited[i])
    and     r10b, [rcx + r9]            ; part of (!credited[i]), 1 (Credited) DEC becomes 0, AND 0 with anything becomes 0, vice versa for non credited
    movzx   r10d, r10b                  ; clear the upper bits (they were still all ones)

    movzx   eax, byte [r8 + r9]         ; rax = term[i]
    add     [r11 + rax*8], r10          ; termTotals[term[i]] += counted units, rax*8 because termTotals is in 64 bits not 8 bits anymore 

    test    r9, r9                      ; reached index 0 ?
    jnz     lorraine




edith:

    sub rbp, 16
    pop rbp
    ret