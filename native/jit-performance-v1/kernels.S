/* Original relocation-free x86-64 System V benchmark kernels. No Java objects,
 * external calls, stack frame, callee-saved registers or privileged opcodes. */
.text
.p2align 6
.globl proof_constant
proof_constant:
    movabsq $0x6a09e667f3bcc909, %rax
    ret
.globl proof_constant_end
proof_constant_end:
.p2align 6
.globl proof_integer
proof_integer:
    movq %rdi, %rax
    testq %rsi, %rsi
    jz 2f
    movabsq $0x9e3779b97f4a7c15, %r8
1:
    xorq %r8, %rax
    rolq $13, %rax
    imulq $1664525, %rax, %rax
    addq $1013904223, %rax
    decq %rsi
    jnz 1b
2:
    ret
.globl proof_integer_end
proof_integer_end:
.p2align 6
.globl proof_branch
proof_branch:
    movq %rdi, %rax
    xorl %ecx, %ecx
    testq %rsi, %rsi
    jz 4f
1:
    testb $1, %al
    jz 2f
    rorq $7, %rax
    addq $0x5bd1e995, %rax
    jmp 3f
2:
    rolq $9, %rax
    xorq $0x27d4eb2d, %rax
3:
    addq %rcx, %rax
    incq %rcx
    cmpq %rsi, %rcx
    jb 1b
4:
    ret
.globl proof_branch_end
proof_branch_end:
.p2align 6
.globl proof_memory
proof_memory:
    movq %rdi, %rax
    xorl %ecx, %ecx
    testq %rsi, %rsi
    jz 2f
1:
    movl %ecx, %r8d
    andl $4095, %r8d
    xorq (%rdx,%r8,8), %rax
    rolq $11, %rax
    addq %rcx, %rax
    incq %rcx
    cmpq %rsi, %rcx
    jb 1b
2:
    ret
.globl proof_memory_end
proof_memory_end:
.section .note.GNU-stack,"",@progbits
