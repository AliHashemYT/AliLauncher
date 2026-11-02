/* Link-check fragment following OpenOrbis 0.5.4's actual bare-metal
 * libunwind section boundaries. These symbols describe real output sections;
 * they are not substitutes for Orbis module registration or a usable JVM PRX.
 */
SECTIONS
{
    .eh_frame : {
        __eh_frame_start = .;
        KEEP(*(.eh_frame .eh_frame.*))
        __eh_frame_end = .;
    }
    .eh_frame_hdr : {
        __eh_frame_hdr_start = .;
        KEEP(*(.eh_frame_hdr))
        __eh_frame_hdr_end = .;
    }
}
INSERT AFTER .rodata;
