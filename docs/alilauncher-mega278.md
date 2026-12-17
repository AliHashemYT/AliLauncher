# AliLauncher 2.78

AliLauncher, created and maintained by AliHashemYT.

## The shader crash, found

2.77 did not fix the crash of 26.4 with Iris and Complementary Reimagined, and its explanation, a lack of memory, was wrong. The new
`native-memory.log` of the PS4 shows no failed request and 538 MiB left.

The fault is in `realloc` of the PS4's C library. A large buffer (229 KiB and more) that becomes smaller goes to `mremap`, which always fails
on the PS4. `realloc` then copies the old, larger length into the new, smaller buffer, and writes over what lies behind it. The graphics driver
makes such a buffer smaller after every large shader it keeps, and only Iris asks it to keep them. Other threads then lost parts of their data.

- All four programs now have an `mremap` that can make a buffer smaller.
- `native/mega278/memory/real_code_test.c` runs `malloc` and `realloc` of the finished programs, their own machine code, on the PC. In
  2.77 one shrink of 512 KiB wrote up to 491520 bytes into memory of others, and `malloc` itself broke at the fifth. In 2.78 none of 20 does.
- In 26.x the heap grows by at most 32 MiB at a time. It took 512 MiB at once before, which the graphics of a shader pack need.

The same fault was in every earlier version, for every game. It may have been behind other crashes without a clear cause.

## Checks

On the PC: the test above for all four programs, and the launcher suites of 2.77. Not yet run on a PS4: 2.78 itself.
