/* Supplement OpenOrbis link.x with real C/C++ lifecycle array boundaries.
 * Undefined weak PIE symbols can otherwise resolve differently through a GOT
 * entry and a relaxed PC-relative reference, producing an invalid exit range.
 */
SECTIONS
{
    .fini_array : ALIGN(8)
    {
        PROVIDE_HIDDEN(__fini_array_start = .);
        KEEP(*(SORT_BY_INIT_PRIORITY(.fini_array.*)))
        KEEP(*(.fini_array))
        PROVIDE_HIDDEN(__fini_array_end = .);
    }
}
INSERT AFTER .init_array;
PROVIDE_HIDDEN(__init_array_start = ADDR(.init_array));
PROVIDE_HIDDEN(__init_array_end = ADDR(.init_array) + SIZEOF(.init_array));
