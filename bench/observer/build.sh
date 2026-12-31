#!/usr/bin/env bash
# Run in a disposable Linux build directory. Never install on the host.
set -euo pipefail
export LC_ALL=C
if [[ $# != 2 && !( $# == 3 && ( $3 == --binary || $3 == --waits || $3 == --mapped || $3 == --fixed ) ) ]]; then
    echo "Usage: build.sh SOURCE_ARCHIVE NEW_DIRECTORY [--binary|--waits|--mapped|--fixed]" >&2
    exit 2
fi
here=$(dirname "$(realpath "$0")")
archive=$(realpath "$1")
mkdir "$2"
out=$(realpath "$2")
cd "$out"
echo "a89fd70efbad6a08c7dbed8d4872e3af30170d9e5ca9dc7906523be95b4e692d  $archive" | sha256sum -c -
tar -xjf "$archive"
cd postgresql-19.0
./configure --prefix=/var/lib/postgresql/local --without-icu --without-readline --without-zlib CFLAGS=-O2
make -j4
make install DESTDIR="$out/stock"
for ext in pg_prewarm pg_buffercache; do
    make -C "contrib/$ext" -j2 install DESTDIR="$out/stock"
done
if [[ ${3:-} == --waits ]]; then
    python3 "$here/instrument_waits.py" .
    make -C src/backend -j4
    cp src/backend/postgres "$out/stock/var/lib/postgresql/local/bin/diagnostic"
    cd "$out/stock/var/lib/postgresql"
    sha256sum local/bin/{postgres,diagnostic} > builds
    tar -cf "$out/waits.tar" local builds
    exit 0
fi
python3 "$here/instrument.py" . "${@:3}"
make -C src/backend -j4
cp src/backend/postgres "$out/stock/var/lib/postgresql/local/bin/observed"
cd "$out/stock/var/lib/postgresql"
sha256sum local/bin/{postgres,observed} > builds
if [[ ${3:-} == --mapped || ${3:-} == --fixed ]]; then
    cc -O2 -Wall -Wextra -Werror -DANDAR_MARKER -x c "$here/mapped.h" -o local/bin/mark
    echo A2 > capture
    sha256sum local/bin/mark >> builds
    tar -cf "$out/mapped.tar" local builds capture
elif [[ ${3:-} == --binary ]]; then
    echo A1 > capture
    tar -cf "$out/binary.tar" local builds capture
else
    tar -cf "$out/observer.tar" local builds
fi
