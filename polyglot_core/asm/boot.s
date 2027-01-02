.global _start
.section .data
msg: .ascii "[ASM] x86_64 Kernel Ready\n"
len = . - msg
.section .text
_start:
 mov $1,%rax
 mov $1,%rdi
 lea msg(%rip),%rsi
 mov $len,%rdx
 syscall
 mov $60,%rax
 xor %rdi,%rdi
 syscall
