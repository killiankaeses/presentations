# Shared by the tools: paths, Chrome, and the two Swift helpers, compiled on first use.
here=${0:A:h}; root=${here:h}
chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# a throwaway Chrome profile, so the user's own Chrome is left alone
profile=${TMPDIR:-/tmp}/deck-tools-chrome
helper(){
  local name=$1
  if [[ ! -x $here/bin/$name || $here/src/$name.swift -nt $here/bin/$name ]]; then
    mkdir -p $here/bin
    swiftc -O -o $here/bin/$name $here/src/$name.swift 2>/dev/null || { echo "could not compile tools/src/$name.swift (swiftc)"; exit 1 }
  fi
  echo $here/bin/$name
}
