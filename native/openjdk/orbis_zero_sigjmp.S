/* Owned System V x86-64 jump pair. Keep public POSIX names paired; do not
 * import native sigsetjmp and combine it with static musl longjmp. */
.text
.p2align 4
.globl ps4jvm_zero_sigsetjmp
#ifndef PS4JVM_ZERO_JUMP_REFERENCE
.globl sigsetjmp
.type ps4jvm_zero_sigsetjmp,@function
.type sigsetjmp,@function
sigsetjmp:
#endif
ps4jvm_zero_sigsetjmp:
    movq %rbx, 0(%rdi)
    movq %rbp, 8(%rdi)
    movq %r12, 16(%rdi)
    movq %r13, 24(%rdi)
    movq %r14, 32(%rdi)
    movq %r15, 40(%rdi)
    leaq 8(%rsp), %rdx
    movq %rdx, 48(%rdi)
    movq (%rsp), %rdx
    movq %rdx, 56(%rdi)
    movq $0, 64(%rdi)
    movq $0, 88(%rdi)
    testl %esi, %esi
    jnz .Lsave_mask
    xorl %eax, %eax
    ret
.Lsave_mask:
    pushq %rdi
    call ps4jvm_zero_jump_save_mask
    popq %rdi
    /* The helper returns zero on success, otherwise a nonzero failure path. */
    ret
#ifndef PS4JVM_ZERO_JUMP_REFERENCE
.size ps4jvm_zero_sigsetjmp,.-ps4jvm_zero_sigsetjmp
.size sigsetjmp,.-sigsetjmp
#endif

.p2align 4
.globl ps4jvm_zero_siglongjmp
#ifndef PS4JVM_ZERO_JUMP_REFERENCE
.globl siglongjmp
.type ps4jvm_zero_siglongjmp,@function
.type siglongjmp,@function
siglongjmp:
#endif
ps4jvm_zero_siglongjmp:
    /* Preserve both arguments and maintain System V call alignment. */
    pushq %rdi
    pushq %rsi
    subq $8, %rsp
    call ps4jvm_zero_jump_restore_mask
    addq $8, %rsp
    popq %rsi
    popq %rdi
    movl %esi, %eax
    testl %eax, %eax
    jnz .Lnonzero_result
    movl $1, %eax
.Lnonzero_result:
    movq 0(%rdi), %rbx
    movq 8(%rdi), %rbp
    movq 16(%rdi), %r12
    movq 24(%rdi), %r13
    movq 32(%rdi), %r14
    movq 40(%rdi), %r15
    movq 48(%rdi), %rsp
    jmp *56(%rdi)
#ifndef PS4JVM_ZERO_JUMP_REFERENCE
.size ps4jvm_zero_siglongjmp,.-ps4jvm_zero_siglongjmp
.size siglongjmp,.-siglongjmp
.section .note.GNU-stack,"",@progbits
#endif
