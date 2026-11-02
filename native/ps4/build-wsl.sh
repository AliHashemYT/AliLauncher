#!/usr/bin/env bash
set -euo pipefail
project=$1
sdk=$2
out=$3
package_mode=${4:-package}
probe=${5:-diagnostic}
authinfo=$(tr -d '\r\n' < "$project/native/ps4/self-authinfo.hex")
if [[ ! "$authinfo" =~ ^[0-9A-Fa-f]{272}$ ]]; then
    printf 'Invalid 136-byte SELF AUTHINFO\n' >&2
    exit 1
fi
if [[ "$probe" != diagnostic && "$probe" != boot ]]; then
    printf 'Unknown probe: %s\n' "$probe" >&2
    exit 1
fi
source=main.cpp
content=IV0000-PSJV00001_00-PS4JAVAPROBE0000
title_id=PSJV00001
title='PS4 Java Runtime Diagnostics'
if [[ "$probe" == boot ]]; then
    source=boot_probe.cpp
    content=IV0000-PSJV00002_00-PS4JAVABOOT00000
    title_id=PSJV00002
    title='PS4 Java Boot Control'
fi
export OO_PS4_TOOLCHAIN="$sdk"
mkdir -p "$out/package/sce_sys/about" "$out/package/sce_module"
clang++ --target=x86_64-pc-freebsd12-elf -std=c++17 -O2 -g -fPIC -funwind-tables -fno-exceptions -fno-rtti -nostdinc++ -isysroot "$sdk" -isystem "$sdk/include" -isystem "$sdk/include/c++/v1" -c "$project/native/ps4/$source" -o "$out/diagnostic.o"
clang++ --target=x86_64-pc-freebsd12-elf -std=c++17 -O2 -g -fPIC -funwind-tables -fno-exceptions -fno-rtti -nostdinc++ -isysroot "$sdk" -isystem "$sdk/include" -isystem "$sdk/include/c++/v1" -c "$project/native/ps4/runtime_host.cpp" -o "$out/runtime_host.o"
ld.lld -m elf_x86_64 -pie --script "$sdk/link.x" --script "$project/native/ps4/crt-arrays.ld" --eh-frame-hdr -o "$out/diagnostic.elf" "$sdk/lib/crt1.o" "$out/diagnostic.o" "$out/runtime_host.o" -L"$sdk/lib" -lc -lkernel -lc++ -lSceVideoOut -lScePad -lSceUserService -lSceSysmodule -lSceSystemService
"$sdk/bin/linux/create-fself" -in "$out/diagnostic.elf" -out "$out/diagnostic.oelf" --eboot "$out/package/eboot.bin" --paid 0x3800000000000011 --authinfo "$authinfo"
if [[ "$package_mode" == no-package ]]; then exit 0; fi
cp "$sdk/samples/graphics/sce_sys/about/right.sprx" "$out/package/sce_sys/about/right.sprx"
cp "$sdk/samples/graphics/sce_module/libc.prx" "$out/package/sce_module/libc.prx"
cp "$sdk/samples/graphics/sce_module/libSceFios2.prx" "$out/package/sce_module/libSceFios2.prx"
python3 "$project/native/ps4/package_icon.py" "$out/package/sce_sys/icon0.png"
pkgtool="$sdk/bin/linux/PkgTool.Core"
export DOTNET_ROLL_FORWARD=Major
cd "$out/package"
"$pkgtool" sfo_new sce_sys/param.sfo
while IFS='|' read -r name type size value; do
    "$pkgtool" sfo_setentry sce_sys/param.sfo "$name" --type "$type" --maxsize "$size" --value "$value"
done <<EOF
APP_TYPE|Integer|4|1
APP_VER|Utf8|8|1.06
ATTRIBUTE|Integer|4|0
CATEGORY|Utf8|4|gd
CONTENT_ID|Utf8|48|$content
DOWNLOAD_DATA_SIZE|Integer|4|0
SYSTEM_VER|Integer|4|0
TITLE|Utf8|128|$title
TITLE_ID|Utf8|12|$title_id
VERSION|Utf8|8|1.06
EOF
"$sdk/bin/linux/create-gp4" -out diagnostic.gp4 --content-id="$content" --files 'eboot.bin sce_sys/about/right.sprx sce_sys/param.sfo sce_sys/icon0.png sce_module/libc.prx sce_module/libSceFios2.prx'
"$pkgtool" pkg_build diagnostic.gp4 "$out"
"$pkgtool" pkg_validate "$out/$content.pkg"
python3 "$project/scripts/verify-ps4-artifacts.py" --output "$out"
printf 'Diagnostic package built. Console execution is unverified.\n'
