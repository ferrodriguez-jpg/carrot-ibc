#!/usr/bin/env bash
# Downloads the case study images from Wix and saves web-sized JPGs in assets/img/cases/<case>/
set -e
W="https://static.wixstatic.com/media/291aaa_"
get() { # case name id
  mkdir -p "assets/img/cases/$1"
  out="assets/img/cases/$1/$2.jpg"
  [ -f "$out" ] && return
  curl -fsSL "$W$3" -o /tmp/src
  convert /tmp/src -resize '1600x1600>' -background white -flatten -strip -quality 82 "$out"
}
get beaconlogistics 01 e4c0c06e51b84e42baacbc759a70f2b1~mv2.png
get beaconlogistics 02 aebe88fae608438e850a66ee48397a1e~mv2.png
get beaconlogistics 03 e1a8b8076b2b4a2db7184d15fd0ea9f5~mv2.png
get beaconlogistics 04 88c4af8d62a5431caf6e762ec48db2c0~mv2.png
get beaconlogistics 05 f87a34ab50c6496595bb1ac09d648879~mv2.png
get beaconlogistics 06 04e586b4a34f4a0f8e1b9d06f82ed8df~mv2.png
get beaconlogistics 07 0d6bc550a73349949fb2db17fe26a76d~mv2.png
get lyrbausa 01 0c780eeeba3d4e8580588c4ba0adef8d~mv2.png
get lyrbausa 02 226b548c53984fc0a521bc58178b6fc6~mv2.png
get lyrbausa 03 2aa12abb36004299bacf09d6afddffbe~mv2.png
get lyrbausa 04 2a83ecd64f154490af3329d6d4c79014~mv2.png
get lyrbausa 05 bc796b2912e94344abb0086d4546bf12~mv2.png
get lyrbausa 06 f9b2b11e3520435aaf5900e23b07d0d2~mv2.png
get disuco 01 3a4655f76f76428eaf4fd191eee93cda~mv2.png
get disuco 02 ee90f5afd2a34a23a5dc7840bbe15480~mv2.jpg
get disuco 03 e790353dc0b64bfbb3863d09f8649f45~mv2.jpg
get disuco 04 78c5119152ee433196c94555c00f9257~mv2.png
get disuco 05 57c3ce914ee64af28d8d4d1147e98225~mv2.png
get disuco 06 3d6925b9571d48489012a59827be638d~mv2.png
get disuco 07 5b4210074e934c61ae602c2c4bf800ba~mv2.png
get disuco 08 7ed98e3b6f84447bb694217bf5ece647~mv2.png
get disuco 09 a471416b31864a71b944cfcc4037e1c4~mv2.png
get disuco 10 beac4c1ee47f40aa902c418283cc211d~mv2.png
get disuco 11 886e57e3daaf4722b05debd1f1d78067~mv2.png
get conekta 01 db113b9ed1424385b91e8b6e8f5b2df1~mv2.png
get conekta 02 6ec633120f0f4e988401afd46c5bad51~mv2.png
get conekta 03 7016644b85ff4335a35a1d06604db202~mv2.png
get conekta 04 d7cc7ad68b4745758fa0ae0f5f9f4d5d~mv2.png
get conekta 05 b21318ecc85d4d78abb499e9e7322244~mv2.png
get conekta 06 22a219dc256648229031515286f20b70~mv2.png
get aduanapp 01 bc0011a4e51f4e1997c3f0a849f3e0d8~mv2.png
get aduanapp 02 431b23825a7d43aab417588579c5911d~mv2.png
get aduanapp 03 04860013c719480cb4b6994825d76c74~mv2.png
get aduanapp 04 c46e2ca9431a4c8582503dfb917a4e74~mv2.png
get aduanapp 05 0a400052ef404f22be8d4485054bcd25~mv2.png
get aduanapp 06 1a2ab0be8c9141afa1b25f99188bcfb4~mv2.png
get aduanapp 07 f698b2f5bbbb4c3e9b1f533d4150bf09~mv2.png
echo done
