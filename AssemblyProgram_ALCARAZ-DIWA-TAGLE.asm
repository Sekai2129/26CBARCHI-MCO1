; ============================================================================
; AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm
;
;   x86-64 implementation of tally_term_units(), taken from the
;   Course Flowchart Annotator:
;
;       tally_term_units  <-  AnnotatedFlowchartModel.getCountedUnits()
;
;   The function walks three parallel byte arrays and accumulates the
;   counted units of every course into the bucket of its term.
;
;   A credited course counts 0 units (CreditedAnnotatedCourse), therefore
;   its units are skipped.  Everything is done branchlessly: instead of an
;   unpredictable "if (!credited[i])" jump, the credited flag is turned
;   into a 0 / 0xFF mask and ANDed with the units byte.
;
;   Build (Linux, System V AMD64 ABI):
;       nasm -f elf64 -O2 AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm -o tally.o
;
;   Build (Windows, Microsoft x64 ABI):
;       nasm -f win64 -DWIN64 AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm -o tally.obj
;
;   Both ABIs are supported by the same source file.  Only the place where
;   the arguments are read differs.
; ============================================================================

section .text
bits 64
default rel

global tally_term_units
global tally_term_units_branch


; ----------------------------------------------------------------------------
; void tally_term_units(const uint8_t *units,      Win64: RCX   SysV: RDI
;                       const uint8_t *credited,   Win64: RDX   SysV: RSI
;                       const uint8_t *term,       Win64: R8    SysV: RDX
;                       long long      n,          Win64: R9    SysV: RCX
;                       long long     *termTotals) Win64: [RSP+40]
;                                                           SysV: R8
;
; termTotals must be zeroed by the caller and must contain at least
; max(term[i]) + 1 entries (the benchmark uses NUM_TERMS = 16).
; credited[i] must be exactly 0 (count) or 1 (already credited).
; ----------------------------------------------------------------------------

tally_term_units:
%ifdef WIN64
    mov     r11, [rsp + 40]             ; 5th argument: termTotals
    push    rbx                         ; rbx is callee-saved on Win64
    ; rcx = units, rdx = credited, r8 = term, r9 = n
%else
    push    rbx                         ; rbx is callee-saved on SysV too
    mov     r9,  rcx                    ; n (save before rcx is reused)
    mov     r11, r8                     ; termTotals
    mov     r8,  rdx                    ; term
    mov     rdx, rsi                    ; credited
    mov     rcx, rdi                    ; units
%endif

    test    r9, r9                      ; n <= 0 ?
    jle     .done

    xor     eax, eax                    ; rax = i = 0

.loop:
    movzx   r10d, byte [rdx + rax]      ; r10 = credited[i]  (0 or 1)
    dec     r10d                        ; 0 -> 0xFFFFFFFF, 1 -> 0
    and     r10b, byte [rcx + rax]      ; mask & units[i]
    movzx   r10d, r10b                  ; r10 = units[i] if not credited, else 0

    movzx   ebx, byte [r8 + rax]        ; rbx = term[i]
    add     [r11 + rbx*8], r10          ; termTotals[term[i]] += r10

    inc     rax
    cmp     rax, r9
    jl      .loop

.done:
    pop     rbx
    ret


; ----------------------------------------------------------------------------
; tally_term_units_branch - identical result, classic conditional version.
;
; This variant exists only for the experiment: it shows the cost of the
; data-dependent branch on credited[i] and lets us compare a branchy
; translation (what a compiler usually emits) with the branchless one.
; ----------------------------------------------------------------------------

tally_term_units_branch:
%ifdef WIN64
    mov     r11, [rsp + 40]
    push    rbx
%else
    push    rbx
    mov     r9,  rcx                    ; n (save before rcx is reused)
    mov     r11, r8
    mov     r8,  rdx
    mov     rdx, rsi
    mov     rcx, rdi
%endif

    test    r9, r9
    jle     .done

    xor     eax, eax

.loop:
    cmp     byte [rdx + rax], 0         ; credited[i] == 0 ?
    jne     .skip                       ; taken for ~10% of the elements

    movzx   ebx, byte [r8 + rax]        ; term[i]
    movzx   r10d, byte [rcx + rax]      ; units[i]
    add     [r11 + rbx*8], r10          ; termTotals[term[i]] += units[i]

.skip:
    inc     rax
    cmp     rax, r9
    jl      .loop

.done:
    pop     rbx
    ret
