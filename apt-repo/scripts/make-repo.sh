#!/bin/bash
# Build a signed apt repository from the .debs in POOL into SITE.
#   make-repo.sh POOL SITE
# Env: APT_SIGNING_KEY (ASCII-armoured private key)
set -euo pipefail
POOL=$1 SITE=$2
SUITE=kiwi COMP=main
mkdir -p "$SITE/pool/$COMP" "$SITE/dists/$SUITE/$COMP/binary-amd64"
find "$POOL" -name '*.deb' -exec cp {} "$SITE/pool/$COMP/" \;

cd "$SITE"
apt-ftparchive --arch amd64 packages pool > "dists/$SUITE/$COMP/binary-amd64/Packages"
gzip -9kf "dists/$SUITE/$COMP/binary-amd64/Packages"
xz -9kf   "dists/$SUITE/$COMP/binary-amd64/Packages"
apt-ftparchive \
    -o APT::FTPArchive::Release::Origin="Kiwi Linux" \
    -o APT::FTPArchive::Release::Label="Kiwi Linux" \
    -o APT::FTPArchive::Release::Suite="$SUITE" \
    -o APT::FTPArchive::Release::Codename="$SUITE" \
    -o APT::FTPArchive::Release::Architectures="amd64 all" \
    -o APT::FTPArchive::Release::Components="$COMP" \
    -o APT::FTPArchive::Release::Description="Kiwi Linux packages" \
    release "dists/$SUITE" > "dists/$SUITE/Release.tmp"
mv "dists/$SUITE/Release.tmp" "dists/$SUITE/Release"

export GNUPGHOME; GNUPGHOME=$(mktemp -d)
echo "$APT_SIGNING_KEY" | gpg --batch --import 2>/dev/null
gpg --batch --yes --armor --export > kiwi-archive-keyring.asc
gpg --batch --yes --export > kiwi-archive-keyring.gpg
gpg --batch --yes --clearsign -o "dists/$SUITE/InRelease" "dists/$SUITE/Release"
gpg --batch --yes -abs -o "dists/$SUITE/Release.gpg" "dists/$SUITE/Release"
gpg --batch --verify "dists/$SUITE/InRelease"
rm -rf "$GNUPGHOME"

# Landing page
{
cat <<HTML
<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kiwi Linux apt repository</title>
<style>body{font-family:system-ui,sans-serif;max-width:760px;margin:48px auto;padding:0 24px;color:#1A1F1B;line-height:1.6}
a{color:#1E4D2B}code,pre{background:#F5F7F3;border:1px solid #DCE3D9;border-radius:6px}pre{padding:12px;overflow-x:auto}code{padding:1px 4px}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 8px;border-bottom:1px solid #DCE3D9}</style></head><body>
<h1>Kiwi Linux apt repository</h1>
<p>Packages for <a href="https://kiwi-linux.github.io">Kiwi Linux</a>. Kiwi Linux systems use this repository automatically.</p>
<pre>Types: deb
URIs: https://kiwi-linux.github.io/apt
Suites: kiwi
Components: main
Signed-By: /usr/share/keyrings/kiwi-archive-keyring.gpg</pre>
<p>Signing key: <a href="kiwi-archive-keyring.asc">kiwi-archive-keyring.asc</a></p>
<h2>Packages</h2><table><tr><th>Package</th><th>Version</th></tr>
HTML
awk '/^Package:/{p=$2} /^Version:/{print "<tr><td>"p"</td><td>"$2"</td></tr>"}' "dists/$SUITE/$COMP/binary-amd64/Packages" | sort -u
echo "</table></body></html>"
} > index.html
touch .nojekyll
echo "repository built: $(grep -c '^Package:' "dists/$SUITE/$COMP/binary-amd64/Packages") packages"
