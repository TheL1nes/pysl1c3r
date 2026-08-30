#! /bin/bash
set -euo pipefail

# Apple Silicon: teach the Docker VM to exec the slicer AppImages.
#
# Docker's binfmt_misc handlers for x86_64 (rosetta / qemu-x86_64) match on the
# first 20 bytes of the ELF header with a mask that requires the ident padding
# (bytes 8-10) to be zero. AppImages stamp their own magic "AI\x02" there, so no
# handler matches and execve fails with ENOEXEC — the tests then report
# "[Errno 8] Exec format error: ...OrcaSlicer-....AppImage".
#
# So register one more handler, identical to the stock one except that those
# three bytes are masked out. It lives in the Docker VM's kernel, not in a
# container, hence the privileged nsenter — and it is lost on every Docker
# restart, so re-apply it on each run (no-op when already present).
if [[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]]; then
  docker run --rm --privileged --pid=host alpine \
    nsenter -t 1 -m -u -i -n -p sh -euc '
      BINFMT=/proc/sys/fs/binfmt_misc
      if [ -e "$BINFMT/appimage-x86_64" ]; then exit 0; fi
      for candidate in /run/rosetta/rosetta /usr/bin/qemu-x86_64; do
        if [ -x "$candidate" ]; then INTERP="$candidate"; break; fi
      done
      if [ -z "${INTERP:-}" ]; then
        echo "no x86_64 interpreter in the Docker VM; is Rosetta emulation on?" >&2
        exit 1
      fi
      printf "%s" ":appimage-x86_64:M::\x7fELF\x02\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\x3e\x00:\xff\xff\xff\xff\xff\xfe\xfe\x00\x00\x00\x00\xff\xff\xff\xff\xff\xfe\xff\xff\xff:$INTERP:POCF" \
        > "$BINFMT/register"
      echo "registered appimage-x86_64 binfmt handler -> $INTERP"
    '
fi

docker run --rm -it \
  --platform linux/amd64 \
  --device /dev/fuse \
  --cap-add SYS_ADMIN \
  --security-opt apparmor:unconfined \
  -v ./src/slicer_engine:/app/src/slicer_engine \
  -v ./src/tests:/app/src/tests \
  slicer-engine-test \
  uv run --no-sync pytest $@
