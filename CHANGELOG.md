# Changelog

## [0.48.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.47.1...v0.48.0) (2027-01-01)


### Features

* **mcp,api:** align chess_list_games with GET /api/games ([#267](https://github.com/stephanejouve/palamede-chessboard/issues/267)) ([#432](https://github.com/stephanejouve/palamede-chessboard/issues/432)) ([30599b3](https://github.com/stephanejouve/palamede-chessboard/commit/30599b35a40a6a1adb08dbb8e2344612cb95a893))
* **mcp,auth:** enforce strict authentication mode on MCP calls ([#268](https://github.com/stephanejouve/palamede-chessboard/issues/268)) ([#434](https://github.com/stephanejouve/palamede-chessboard/issues/434)) ([45846ae](https://github.com/stephanejouve/palamede-chessboard/commit/45846ae361e5a3d5318576c655127d38509d4370))
* **mcp,coach:** expose coach exercises, progress and report tools ([#265](https://github.com/stephanejouve/palamede-chessboard/issues/265)) ([#433](https://github.com/stephanejouve/palamede-chessboard/issues/433)) ([04bad3a](https://github.com/stephanejouve/palamede-chessboard/commit/04bad3aa6b52520aa4924bc2f599fed66381dddd))
* **viewer:** barre de statut matériel unifiée et endpoint /api/hardware/status ([#147](https://github.com/stephanejouve/palamede-chessboard/issues/147), [#298](https://github.com/stephanejouve/palamede-chessboard/issues/298), [#396](https://github.com/stephanejouve/palamede-chessboard/issues/396)) ([#429](https://github.com/stephanejouve/palamede-chessboard/issues/429)) ([3425481](https://github.com/stephanejouve/palamede-chessboard/commit/3425481717cf0a92265b132097795d1e642da331))
* **viewer:** pratiquer depuis la position d'étude — Réviser depuis ici et Jouer vs Maia ([#407](https://github.com/stephanejouve/palamede-chessboard/issues/407), [#320](https://github.com/stephanejouve/palamede-chessboard/issues/320)) ([#428](https://github.com/stephanejouve/palamede-chessboard/issues/428)) ([2de5224](https://github.com/stephanejouve/palamede-chessboard/commit/2de5224b89c00252f2c6177422dbbc8575d9f400))
* **viewer:** un rechargement garde la lecture ou la révision en cours ([#427](https://github.com/stephanejouve/palamede-chessboard/issues/427)) ([3367abc](https://github.com/stephanejouve/palamede-chessboard/commit/3367abc2a4d1a3cacd71133647b994d1f8ecedd8))


### Bug Fixes

* **viewer,mcp:** align French refusal feedback on moves and game-end actions ([#332](https://github.com/stephanejouve/palamede-chessboard/issues/332)) ([#431](https://github.com/stephanejouve/palamede-chessboard/issues/431)) ([a94d39d](https://github.com/stephanejouve/palamede-chessboard/commit/a94d39df7f5da112efe4da48c9ee30d43200ab14))
* **viewer:** reset stale role, result and pin on game switch ([#337](https://github.com/stephanejouve/palamede-chessboard/issues/337)) ([#430](https://github.com/stephanejouve/palamede-chessboard/issues/430)) ([ce7d4ff](https://github.com/stephanejouve/palamede-chessboard/commit/ce7d4ff76571617daa55c6d0438920f60e0ee630))


### Tests

* **mcp:** strengthen HTTP/MCP parity and docs contract tests ([#269](https://github.com/stephanejouve/palamede-chessboard/issues/269)) ([#435](https://github.com/stephanejouve/palamede-chessboard/issues/435)) ([d9c4e44](https://github.com/stephanejouve/palamede-chessboard/commit/d9c4e44658f242af9e71bec94d7675aaf53ef0a6))
* **viewer:** la restauration au rechargement ne s'exécute qu'une fois ([#437](https://github.com/stephanejouve/palamede-chessboard/issues/437)) ([c8cd3ee](https://github.com/stephanejouve/palamede-chessboard/commit/c8cd3eea01b0307cc9cecc3ee72988cb506d612e))

## [0.47.1](https://github.com/stephanejouve/palamede-chessboard/compare/v0.47.0...v0.47.1) (2026-12-28)


### Bug Fixes

* **viewer:** retours du smoke 0.47.0 — onglet Étude en révision, en-tête, voyant ([#425](https://github.com/stephanejouve/palamede-chessboard/issues/425)) ([9aa9585](https://github.com/stephanejouve/palamede-chessboard/commit/9aa9585c310ada43a39e270d55c9b6365f305338))

## [0.47.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.46.0...v0.47.0) (2026-12-28)


### Features

* **repertoire:** notes de l'étude en révision, introduction de chapitre gardée ([#422](https://github.com/stephanejouve/palamede-chessboard/issues/422)) ([fb0df88](https://github.com/stephanejouve/palamede-chessboard/commit/fb0df88888cc95bb6361ee5763344ad7f000dae2))
* **viewer:** mise en page sur un écran, échiquier fixe et onglets ([#424](https://github.com/stephanejouve/palamede-chessboard/issues/424)) ([de0c342](https://github.com/stephanejouve/palamede-chessboard/commit/de0c3424a209b8447bc27472a1447e5302c43240))

## [0.46.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.45.0...v0.46.0) (2026-12-27)


### Features

* **viewer:** arbre de variantes du répertoire, avec badges des coups à éviter ([#420](https://github.com/stephanejouve/palamede-chessboard/issues/420)) ([7c07325](https://github.com/stephanejouve/palamede-chessboard/commit/7c073253dd7a41831b86ebebb0b91899979b03d6))

## [0.45.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.44.0...v0.45.0) (2026-12-26)


### Features

* **repertoire:** nom de l'ouverture et chapitres d'étude en révision, en lecture et pour le coach ([#416](https://github.com/stephanejouve/palamede-chessboard/issues/416)) ([66a0c8a](https://github.com/stephanejouve/palamede-chessboard/commit/66a0c8a9b9972caddbdb5b557e622f82c1292e11))
* **repertoire:** réviser un seul chapitre d'étude ([#419](https://github.com/stephanejouve/palamede-chessboard/issues/419)) ([f2f770f](https://github.com/stephanejouve/palamede-chessboard/commit/f2f770f152357abad06591adfb57751449f1aed4))
* **viewer:** fil d'Ariane de l'ouverture permanent, au-dessus des commentaires ([#418](https://github.com/stephanejouve/palamede-chessboard/issues/418)) ([5c1ddeb](https://github.com/stephanejouve/palamede-chessboard/commit/5c1ddeb3c340b8eed7fb677b5a4495b3e071dca9))

## [0.44.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.43.0...v0.44.0) (2026-12-26)


### Features

* **coach:** the coach reads the player's repertoire, lines and positions ([#407](https://github.com/stephanejouve/palamede-chessboard/issues/407)) ([#412](https://github.com/stephanejouve/palamede-chessboard/issues/412)) ([a439f0e](https://github.com/stephanejouve/palamede-chessboard/commit/a439f0ed656662ab9403d1ebc5e295cb99463aa6))
* **viewer:** « Copier la ligne », the line shown as PGN on the clipboard ([#413](https://github.com/stephanejouve/palamede-chessboard/issues/413)) ([23b1f0b](https://github.com/stephanejouve/palamede-chessboard/commit/23b1f0bf2289fbeb96aa4f63c24e7ee8c7aab214))


### Tests

* **coach:** guard explain's NOT_FOUND and bound the FEN in MCP too ([#407](https://github.com/stephanejouve/palamede-chessboard/issues/407)) ([#415](https://github.com/stephanejouve/palamede-chessboard/issues/415)) ([a78cb35](https://github.com/stephanejouve/palamede-chessboard/commit/a78cb35b10179a6750411ef2ccdd9e1b6afaac32))

## [0.43.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.42.0...v0.43.0) (2026-12-25)


### Features

* **repertoire:** pawn structures of a position and their typical plans ([#407](https://github.com/stephanejouve/palamede-chessboard/issues/407)) ([#410](https://github.com/stephanejouve/palamede-chessboard/issues/410)) ([7b1bc96](https://github.com/stephanejouve/palamede-chessboard/commit/7b1bc969199d25d2820a16c70fb27f85a536287a))
* **repertoire:** read the repertoire in the viewer, its variations included ([#407](https://github.com/stephanejouve/palamede-chessboard/issues/407)) ([#409](https://github.com/stephanejouve/palamede-chessboard/issues/409)) ([0126425](https://github.com/stephanejouve/palamede-chessboard/commit/012642538792d6c8f91f23dd746454ef51e8a6fc))

## [0.42.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.41.0...v0.42.0) (2026-12-25)


### Features

* **viewer:** Chessconnect Adapter API v1, an eBoard driven from Chrome ([#396](https://github.com/stephanejouve/palamede-chessboard/issues/396)) ([#405](https://github.com/stephanejouve/palamede-chessboard/issues/405)) ([780f967](https://github.com/stephanejouve/palamede-chessboard/commit/780f96776642e991cb302aac67cda5f9596f47ad))

## [0.41.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.40.0...v0.41.0) (2026-12-25)


### Features

* **coach:** draw arrows and squares on a game over MCP, outside the PGN ([#395](https://github.com/stephanejouve/palamede-chessboard/issues/395)) ([#403](https://github.com/stephanejouve/palamede-chessboard/issues/403)) ([09bae0a](https://github.com/stephanejouve/palamede-chessboard/commit/09bae0a50f695d2671336b2acb87165bc02a759e))

## [0.40.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.39.0...v0.40.0) (2026-12-25)


### Features

* **repertoire:** import a real Lichess study ([#373](https://github.com/stephanejouve/palamede-chessboard/issues/373), step 3e) ([#401](https://github.com/stephanejouve/palamede-chessboard/issues/401)) ([fd6f3f1](https://github.com/stephanejouve/palamede-chessboard/commit/fd6f3f1a25592b263400640fd25b7b67d472f788))
* **viewer:** « réessaie » after a miss in review, for every device ([#399](https://github.com/stephanejouve/palamede-chessboard/issues/399)) ([#400](https://github.com/stephanejouve/palamede-chessboard/issues/400)) ([9ca81b9](https://github.com/stephanejouve/palamede-chessboard/commit/9ca81b9c8fe566a3858c85850f0656d8cf4fd0a6))
* **viewer:** draw a study's arrows and coloured squares on the board ([#395](https://github.com/stephanejouve/palamede-chessboard/issues/395)) ([#398](https://github.com/stephanejouve/palamede-chessboard/issues/398)) ([9d0f9c5](https://github.com/stephanejouve/palamede-chessboard/commit/9d0f9c5cab0b40ca0aacb01e1d8c9ab10ac1f57c))

## [0.39.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.38.0...v0.39.0) (2026-12-23)


### Features

* **repertoire:** build the repertoire file after file ([#373](https://github.com/stephanejouve/palamede-chessboard/issues/373), step 3d) ([#393](https://github.com/stephanejouve/palamede-chessboard/issues/393)) ([a672de1](https://github.com/stephanejouve/palamede-chessboard/commit/a672de183b2ec82bb8c0af938a9358335c3650e1))

## [0.38.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.37.0...v0.38.0) (2026-12-23)


### Features

* **repertoire:** import a multi-chapter PGN, merged into one tree ([#373](https://github.com/stephanejouve/palamede-chessboard/issues/373), step 3a) ([#389](https://github.com/stephanejouve/palamede-chessboard/issues/389)) ([1056790](https://github.com/stephanejouve/palamede-chessboard/commit/1056790ff38e08848c0c93f9880982187a83cc2e))
* **repertoire:** spaced review of the repertoire, judged by the server ([#373](https://github.com/stephanejouve/palamede-chessboard/issues/373), step 3b) ([#391](https://github.com/stephanejouve/palamede-chessboard/issues/391)) ([13b6891](https://github.com/stephanejouve/palamede-chessboard/commit/13b68911db89ccfb630d05560d3111ee97357374))
* **viewer:** « Mon répertoire », import and spaced review on the board ([#373](https://github.com/stephanejouve/palamede-chessboard/issues/373), step 3c) ([#392](https://github.com/stephanejouve/palamede-chessboard/issues/392)) ([29e5c5c](https://github.com/stephanejouve/palamede-chessboard/commit/29e5c5c7e83d412fb7cf293022a1a934b87da4c1))

## [0.37.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.36.0...v0.37.0) (2026-12-20)


### Features

* **drill:** suivi de maîtrise des passages travaillés ([#376](https://github.com/stephanejouve/palamede-chessboard/issues/376), étape 3, PR 2/3) ([#384](https://github.com/stephanejouve/palamede-chessboard/issues/384)) ([b188f9d](https://github.com/stephanejouve/palamede-chessboard/commit/b188f9db2c6a81e70645b1e773146a9368e1e37a))

## [0.36.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.35.0...v0.36.0) (2026-12-14)


### Features

* **drill:** s'entraîner sur un passage d'une partie importée, le serveur joue l'adversaire ([#376](https://github.com/stephanejouve/palamede-chessboard/issues/376), étape 3) ([#381](https://github.com/stephanejouve/palamede-chessboard/issues/381)) ([0190468](https://github.com/stephanejouve/palamede-chessboard/commit/0190468ad83c75d4233f0e715bb96c144c2a16a2))

## [0.35.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.34.0...v0.35.0) (2026-12-14)


### Features

* **viewer:** section « Parties importées » — importer, rejouer, télécharger, supprimer ([#376](https://github.com/stephanejouve/palamede-chessboard/issues/376), étape 2) ([#379](https://github.com/stephanejouve/palamede-chessboard/issues/379)) ([2198d81](https://github.com/stephanejouve/palamede-chessboard/commit/2198d8174bf919b246a199c8cef23a5aa42f2892))

## [0.34.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.33.0...v0.34.0) (2026-12-14)


### Features

* **imports:** importer une partie finie (PGN ou lien Lichess), privée à son joueur ([#376](https://github.com/stephanejouve/palamede-chessboard/issues/376), étape 1) ([#377](https://github.com/stephanejouve/palamede-chessboard/issues/377)) ([ce6fbe0](https://github.com/stephanejouve/palamede-chessboard/commit/ce6fbe0037aa07b29db89ac20b12301cfaafc0f2))

## [0.33.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.32.0...v0.33.0) (2026-12-10)


### Features

* **repertoire:** per-player opening repertoire, stored and served by token ([#373](https://github.com/stephanejouve/palamede-chessboard/issues/373), step 1) ([#374](https://github.com/stephanejouve/palamede-chessboard/issues/374)) ([8484061](https://github.com/stephanejouve/palamede-chessboard/commit/8484061762479655fce1607cddeefcd89af9de48))

## [0.32.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.31.0...v0.32.0) (2026-11-28)


### Features

* **admin:** administration of the accounts, the recovery token asked again for each action ([#362](https://github.com/stephanejouve/palamede-chessboard/issues/362)) ([#369](https://github.com/stephanejouve/palamede-chessboard/issues/369)) ([2acbad1](https://github.com/stephanejouve/palamede-chessboard/commit/2acbad1ba251802b703b13e0ca2bfd81cdcb0dfd))

## [0.31.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.30.0...v0.31.0) (2026-11-21)


### Features

* **players:** disable an account, delete one no game names ([#362](https://github.com/stephanejouve/palamede-chessboard/issues/362)) ([db59666](https://github.com/stephanejouve/palamede-chessboard/commit/db59666027ec2964a106d7a4306d041395ffbcb1))
* **players:** disable an account, delete one no game names ([#362](https://github.com/stephanejouve/palamede-chessboard/issues/362)) ([b6a31ea](https://github.com/stephanejouve/palamede-chessboard/commit/b6a31ea51456ef69b28153864c5ad335097d246a))

## [0.30.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.29.0...v0.30.0) (2026-11-17)


### Features

* **chessnut:** pairing the board by a short code, the token written 0600 ([#351](https://github.com/stephanejouve/palamede-chessboard/issues/351), [#227](https://github.com/stephanejouve/palamede-chessboard/issues/227)) ([#360](https://github.com/stephanejouve/palamede-chessboard/issues/360)) ([988d4a8](https://github.com/stephanejouve/palamede-chessboard/commit/988d4a801004dfd272682fcc4c8f57ebfbb84a52))


### Bug Fixes

* **viewer:** the sign-up asks the name first, the recovery token once the account exists ([#351](https://github.com/stephanejouve/palamede-chessboard/issues/351)) ([#358](https://github.com/stephanejouve/palamede-chessboard/issues/358)) ([295e94c](https://github.com/stephanejouve/palamede-chessboard/commit/295e94c71d2eded4478be7ae17b2848a94acb08e))

## [0.29.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.28.1...v0.29.0) (2026-11-16)


### Features

* **players:** open sign-up, names of the games kept, the recovery token once ([#351](https://github.com/stephanejouve/palamede-chessboard/issues/351)) ([#356](https://github.com/stephanejouve/palamede-chessboard/issues/356)) ([d3cd052](https://github.com/stephanejouve/palamede-chessboard/commit/d3cd0523f3a69efa873e6345d579c78d35dda10d))
* **players:** pairing a board by a short code, the device token once ([#351](https://github.com/stephanejouve/palamede-chessboard/issues/351), [#227](https://github.com/stephanejouve/palamede-chessboard/issues/227)) ([#357](https://github.com/stephanejouve/palamede-chessboard/issues/357)) ([c6a9997](https://github.com/stephanejouve/palamede-chessboard/commit/c6a99971e1ad2ce9266d301b35d516acf1808896))
* **players:** token classes, last use, the idle browser token, a player's own tokens ([#351](https://github.com/stephanejouve/palamede-chessboard/issues/351)) ([#354](https://github.com/stephanejouve/palamede-chessboard/issues/354)) ([e88c92a](https://github.com/stephanejouve/palamede-chessboard/commit/e88c92a4a7dbee1c1c9a0bd616d5bf34defeed20))
* **viewer:** exercises with the mouse, an empty answer asked again, no abandon for an untouched game ([#350](https://github.com/stephanejouve/palamede-chessboard/issues/350)) ([#352](https://github.com/stephanejouve/palamede-chessboard/issues/352)) ([92b2760](https://github.com/stephanejouve/palamede-chessboard/commit/92b276029cd2cd1f270dcebbde99d11b11ee85a2))
* **viewer:** the browser session in an HttpOnly cookie, sign-out, cross-site writes refused ([#351](https://github.com/stephanejouve/palamede-chessboard/issues/351), [#350](https://github.com/stephanejouve/palamede-chessboard/issues/350)) ([#355](https://github.com/stephanejouve/palamede-chessboard/issues/355)) ([8d588f1](https://github.com/stephanejouve/palamede-chessboard/commit/8d588f1643fafcc37e9546b6188b664c2ba4c58a))

## [0.28.1](https://github.com/stephanejouve/palamede-chessboard/compare/v0.28.0...v0.28.1) (2026-11-12)


### Bug Fixes

* **coach:** a second start returns the untouched game, never a twin ([#347](https://github.com/stephanejouve/palamede-chessboard/issues/347)) ([#348](https://github.com/stephanejouve/palamede-chessboard/issues/348)) ([d87d7a7](https://github.com/stephanejouve/palamede-chessboard/commit/d87d7a70d0297958c934c787cd2f8b5e06592169))

## [0.28.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.27.2...v0.28.0) (2026-11-12)


### Features

* **mcp:** docs/mcp-tools.json and the HTTP twin of every tool ; end refusals logged, clock texts of the domain ([#269](https://github.com/stephanejouve/palamede-chessboard/issues/269)) ([#344](https://github.com/stephanejouve/palamede-chessboard/issues/344)) ([d8bd422](https://github.com/stephanejouve/palamede-chessboard/commit/d8bd422160985e069afa1e618660d98a5f759ef6))


### Bug Fixes

* **viewer:** the refusal banner stays above the board, seen ([#332](https://github.com/stephanejouve/palamede-chessboard/issues/332)) ([#346](https://github.com/stephanejouve/palamede-chessboard/issues/346)) ([bb34922](https://github.com/stephanejouve/palamede-chessboard/commit/bb34922e2ad3247d0d5ed7414ffaba4a7a6f7d25))

## [0.27.2](https://github.com/stephanejouve/palamede-chessboard/compare/v0.27.1...v0.27.2) (2026-11-11)


### Bug Fixes

* **mcp:** the refusals in French, the viewer's texts, the codes unchanged ([#332](https://github.com/stephanejouve/palamede-chessboard/issues/332)) ([#340](https://github.com/stephanejouve/palamede-chessboard/issues/340)) ([0f04003](https://github.com/stephanejouve/palamede-chessboard/commit/0f04003daeb55455c106e3a0c924167bafe4c4c8))
* **viewer:** the role and the last move of the game shown, no silent drop, the domain's refusals ([#337](https://github.com/stephanejouve/palamede-chessboard/issues/337), [#332](https://github.com/stephanejouve/palamede-chessboard/issues/332)) ([#343](https://github.com/stephanejouve/palamede-chessboard/issues/343)) ([e8f10e1](https://github.com/stephanejouve/palamede-chessboard/commit/e8f10e1f9ab09e6de1ddd0cfd892f9ac7afc6b22))

## [0.27.1](https://github.com/stephanejouve/palamede-chessboard/compare/v0.27.0...v0.27.1) (2026-11-11)


### Bug Fixes

* **clock:** the flag falls at 0:00 in every game, a late move is refused ([#331](https://github.com/stephanejouve/palamede-chessboard/issues/331)) ([#338](https://github.com/stephanejouve/palamede-chessboard/issues/338)) ([c27eaf9](https://github.com/stephanejouve/palamede-chessboard/commit/c27eaf96622c27dd707c7383815a53c7fab0d69e))

## [0.27.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.26.0...v0.27.0) (2026-11-11)


### Features

* **clock:** no move before the clock, FIDE 6.6 and 6.2.1 ([#330](https://github.com/stephanejouve/palamede-chessboard/issues/330)) ([#336](https://github.com/stephanejouve/palamede-chessboard/issues/336)) ([7d9d3b2](https://github.com/stephanejouve/palamede-chessboard/commit/7d9d3b22ba4653f5cdc9bf20f059c72a4f813246))
* **cours:** lessons created by one server operation, by MCP or HTTP ([#323](https://github.com/stephanejouve/palamede-chessboard/issues/323), step 1) ([#329](https://github.com/stephanejouve/palamede-chessboard/issues/329)) ([4d8834e](https://github.com/stephanejouve/palamede-chessboard/commit/4d8834eebb72758eed9199c0ba8c5713d43368f5))

## [0.26.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.25.0...v0.26.0) (2026-11-10)


### Features

* **clock:** la réponse attend la pendule, lancée d'un clic ou coupée ([#316](https://github.com/stephanejouve/palamede-chessboard/issues/316)) ([#317](https://github.com/stephanejouve/palamede-chessboard/issues/317)) ([94ceb0b](https://github.com/stephanejouve/palamede-chessboard/commit/94ceb0bda1b3866a35aad77eea1c2323e151b5a6))
* **viewer:** refused moves said in French, above the board ([#322](https://github.com/stephanejouve/palamede-chessboard/issues/322)) ([#326](https://github.com/stephanejouve/palamede-chessboard/issues/326)) ([77635d4](https://github.com/stephanejouve/palamede-chessboard/commit/77635d40bcd1b796c9b5f8b28fd693c83fedaac2))


### Bug Fixes

* **viewer:** a board already over is said as such, a move or its UCI (review [#326](https://github.com/stephanejouve/palamede-chessboard/issues/326)) ([#327](https://github.com/stephanejouve/palamede-chessboard/issues/327)) ([d2f3a39](https://github.com/stephanejouve/palamede-chessboard/commit/d2f3a3971cc9f11aff0254c8f9bb4cd7ac45eb9a))

## [0.25.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.24.0...v0.25.0) (2026-11-09)


### Features

* **viewer:** propose, accept or decline a draw and resign with the mouse ([#314](https://github.com/stephanejouve/palamede-chessboard/issues/314)) ([ddbb4a6](https://github.com/stephanejouve/palamede-chessboard/commit/ddbb4a669cfe4bff6544b053fe7a6bd3d3fff873))

## [0.24.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.23.1...v0.24.0) (2026-11-09)


### Features

* **coach:** recompute the stored attacked exercises ([#313](https://github.com/stephanejouve/palamede-chessboard/issues/313)) ([cd46f1f](https://github.com/stephanejouve/palamede-chessboard/commit/cd46f1f7eab407d373f31df84c7054000c5a574e))


### Bug Fixes

* **clock:** resign and agreed draw under the game lock, result header read alone ([#291](https://github.com/stephanejouve/palamede-chessboard/issues/291)) ([374a81d](https://github.com/stephanejouve/palamede-chessboard/commit/374a81dd421ca5a0fee42f87a1dc6fcc085c6351))
* **coach:** « en prise » évalue l'échange sur la case ([811b505](https://github.com/stephanejouve/palamede-chessboard/commit/811b5053dbe3395ce77c5be5f762352c8a34981d))
* **coach:** en prise is the exchange on the square ([3f3a8ea](https://github.com/stephanejouve/palamede-chessboard/commit/3f3a8eaabc7bda879cdcdef8c1b556fb84ba0d48))
* **commentary:** borner le side-car et refuser les parties inconnues ([6545bb8](https://github.com/stephanejouve/palamede-chessboard/commit/6545bb85ff2ee3b281ca6684b981d5f63a8b636e))
* **commentary:** bound the side-car and refuse unknown games ([3a4c0fb](https://github.com/stephanejouve/palamede-chessboard/commit/3a4c0fbeb2e390357e274a60a13366e6d1d5b487))
* **commentary:** exiger un jeton de joueur sur POST /api/commentary ([1656a29](https://github.com/stephanejouve/palamede-chessboard/commit/1656a29d548af88121d9f018481592b5afc1a353))
* **commentary:** require a player token on POST /api/commentary ([76804a4](https://github.com/stephanejouve/palamede-chessboard/commit/76804a43f78766dff8ee132f399ff1a12b7df59c))
* **exercise:** la consigne d'abord, l'erreur d'origine en contexte ([f505858](https://github.com/stephanejouve/palamede-chessboard/commit/f505858de6ffb486865db249f7bb9848012f81fe))
* **exercise:** the order first, the mistake of the game as context ([2050e7a](https://github.com/stephanejouve/palamede-chessboard/commit/2050e7a0c57afda446a0a5742becfda5889ec08c))
* **state:** refuse a move on a finished game ([59bd084](https://github.com/stephanejouve/palamede-chessboard/commit/59bd084455d6b4fdb76861a6253d2fd252c106e1)), closes [#299](https://github.com/stephanejouve/palamede-chessboard/issues/299)
* **state:** refuser un coup sur une partie terminée ([35ca3e3](https://github.com/stephanejouve/palamede-chessboard/commit/35ca3e3c9052c986d67a212fc949bb4471adc66c))

## [0.23.1](https://github.com/stephanejouve/palamede-chessboard/compare/v0.23.0...v0.23.1) (2026-11-07)


### Bug Fixes

* **clock:** the clock stops when a game ends without a move ([#288](https://github.com/stephanejouve/palamede-chessboard/issues/288)) ([3593db7](https://github.com/stephanejouve/palamede-chessboard/commit/3593db7113b07e9efd14ee4ddcd6196901f2e3b2))

## [0.23.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.22.0...v0.23.0) (2026-11-07)


### Features

* **players:** one-off backfill of the relay teams ([#284](https://github.com/stephanejouve/palamede-chessboard/issues/284)) ([b0ce7d0](https://github.com/stephanejouve/palamede-chessboard/commit/b0ce7d0080014eef85e37e573c9dfe1a4aa9d856))
* **players:** relay teams declared per game ([#281](https://github.com/stephanejouve/palamede-chessboard/issues/281)) ([665f6c9](https://github.com/stephanejouve/palamede-chessboard/commit/665f6c9a77cb426109c5ab986d60c42b0a9e1572))

## [0.22.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.21.0...v0.22.0) (2026-11-07)


### Features

* **mcp:** chess_whoami and chess_seat, the MCP twins of /api/me and /seat ([#272](https://github.com/stephanejouve/palamede-chessboard/issues/272)) ([e8e9666](https://github.com/stephanejouve/palamede-chessboard/commit/e8e96668efb8e715185468ecb140866f4543d781))


### Refactor

* **mcp:** split the tool handlers by family, like the schemas ([#270](https://github.com/stephanejouve/palamede-chessboard/issues/270)) ([8a13e85](https://github.com/stephanejouve/palamede-chessboard/commit/8a13e85864c850ed4be78d59cc6ab8fd09ab4fe3))


### Tests

* **mcp:** chess_seat with an unreadable registry is REGISTRY_UNREADABLE ([#273](https://github.com/stephanejouve/palamede-chessboard/issues/273)) ([8619ed5](https://github.com/stephanejouve/palamede-chessboard/commit/8619ed5bd040b25b3e2e893b86a69ad070676e23))

## [0.21.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.20.1...v0.21.0) (2026-11-07)


### Features

* **viewer:** « mes parties » filters the game selector by the token's player ([#249](https://github.com/stephanejouve/palamede-chessboard/issues/249)) ([75af61a](https://github.com/stephanejouve/palamede-chessboard/commit/75af61a9a7a842d5b667b117edec9067a823f59c))


### Bug Fixes

* **clock:** a declaration left by a dead bridge expires ([#257](https://github.com/stephanejouve/palamede-chessboard/issues/257)) ([7016f0a](https://github.com/stephanejouve/palamede-chessboard/commit/7016f0a38b37eeed4d052c068abbbbfb356e1059))
* **durability:** fsync the parent directory after the arbiter's cursor, pidfile and the observations' rotation ([#256](https://github.com/stephanejouve/palamede-chessboard/issues/256)) ([e8549c3](https://github.com/stephanejouve/palamede-chessboard/commit/e8549c3e143503393fd2205933268cc816d0ee64))
* **storage:** PGN, clock, prefs and Elo cache writes fsync the parent directory ([#248](https://github.com/stephanejouve/palamede-chessboard/issues/248)) ([4c7ea76](https://github.com/stephanejouve/palamede-chessboard/commit/4c7ea767cb9535db131304337905c6b281a5bac3))
* **viewer:** « Mes exercices » reads its list once more when the exercise shown ends ([#255](https://github.com/stephanejouve/palamede-chessboard/issues/255)) ([d7df08a](https://github.com/stephanejouve/palamede-chessboard/commit/d7df08a829f324b9332d17155144d8eb3edfc767))
* **viewer:** an exercise only abandoned stays « à faire », an abandon is counted apart ([#250](https://github.com/stephanejouve/palamede-chessboard/issues/250)) ([8ca5b99](https://github.com/stephanejouve/palamede-chessboard/commit/8ca5b990872946730f1ee932dc11f4a86157b8ab))


### Refactor

* **guard:** the positions the guard compares to move to chess_engine_positions ([#253](https://github.com/stephanejouve/palamede-chessboard/issues/253)) ([131e76c](https://github.com/stephanejouve/palamede-chessboard/commit/131e76c1a116f8c04f1f5ebb0926e95799f87a7f))

## [0.20.1](https://github.com/stephanejouve/palamede-chessboard/compare/v0.20.0...v0.20.1) (2026-11-05)


### Bug Fixes

* **viewer:** an exercise tried only by abandons is red, not « à faire » ([#243](https://github.com/stephanejouve/palamede-chessboard/issues/243)) ([5eebd85](https://github.com/stephanejouve/palamede-chessboard/commit/5eebd857cb4fed3a43de3a9b9ecd64a95b75f856))

## [0.20.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.19.1...v0.20.0) (2026-11-05)


### Features

* **viewer:** « Mes exercices » shows a short list, the rest behind a filter ([#233](https://github.com/stephanejouve/palamede-chessboard/issues/233)) ([bc8fd11](https://github.com/stephanejouve/palamede-chessboard/commit/bc8fd1142f5141d8efa0c332475030ad201fe7a7))
* **viewer:** an exercise band under the board says its motif, family, rule, and takes the squares ([#239](https://github.com/stephanejouve/palamede-chessboard/issues/239)) ([4830395](https://github.com/stephanejouve/palamede-chessboard/commit/4830395da7d3cbc0fc82cc3cc5680edfa3084b06))
* **viewer:** each exercise says where the player stands, in colour and words ([#242](https://github.com/stephanejouve/palamede-chessboard/issues/242)) ([c39c430](https://github.com/stephanejouve/palamede-chessboard/commit/c39c430c1567c6d42d325448fd9fb0250574704e))
* **viewer:** the 🔑 button says whose token is held ([#231](https://github.com/stephanejouve/palamede-chessboard/issues/231)) ([115c472](https://github.com/stephanejouve/palamede-chessboard/commit/115c472eafed7b0e799ce44cfe92c99f27315087))


### Bug Fixes

* **board-facts:** a defended piece attacked by the king is not hanging ([#236](https://github.com/stephanejouve/palamede-chessboard/issues/236)) ([8a49016](https://github.com/stephanejouve/palamede-chessboard/commit/8a49016966057e9689cc38a9d1cdf466fff4faf0))
* **viewer:** a read of the game shown before is dropped when it comes back ([#241](https://github.com/stephanejouve/palamede-chessboard/issues/241)) ([14ddf7b](https://github.com/stephanejouve/palamede-chessboard/commit/14ddf7b881e864a62aad03f8bded62786b2ece8e))
* **viewer:** the coach answer box shows first in the panel and takes the focus ([#235](https://github.com/stephanejouve/palamede-chessboard/issues/235)) ([a77192c](https://github.com/stephanejouve/palamede-chessboard/commit/a77192c080169db5342c48443099c8a73243b6d5))
* **viewer:** without a known motif, the exercise band shows the family alone ([#240](https://github.com/stephanejouve/palamede-chessboard/issues/240)) ([a0ece4e](https://github.com/stephanejouve/palamede-chessboard/commit/a0ece4e0581c2e99d1e277e339a84ddbf9c1d374))

## [0.19.1](https://github.com/stephanejouve/palamede-chessboard/compare/v0.19.0...v0.19.1) (2026-11-05)


### Bug Fixes

* **state:** a draw only once it took place ([#223](https://github.com/stephanejouve/palamede-chessboard/issues/223)) ([6b0642a](https://github.com/stephanejouve/palamede-chessboard/commit/6b0642a154aead613facf53d5612fa70b3ba17de))

## [0.19.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.18.2...v0.19.0) (2026-11-05)


### Features

* **coach:** a player's progress, read from the coach's store ([#216](https://github.com/stephanejouve/palamede-chessboard/issues/216)) ([b9fb809](https://github.com/stephanejouve/palamede-chessboard/commit/b9fb809aa40f6d4c3a80b7eee1d59cc343751e66))
* **coach:** complete the older reports with game_date and plies ([#217](https://github.com/stephanejouve/palamede-chessboard/issues/217)) ([5a71d87](https://github.com/stephanejouve/palamede-chessboard/commit/5a71d87dc1cc2665f3bcb9c04b2ddc1978a1a2c4))
* **coach:** count an abandoned exercise apart ([#213](https://github.com/stephanejouve/palamede-chessboard/issues/213)) ([f187c07](https://github.com/stephanejouve/palamede-chessboard/commit/f187c072955cac75d2f24a9d7a585fe3912b3d11))
* **viewer:** the « Mes exercices » panel ([#218](https://github.com/stephanejouve/palamede-chessboard/issues/218)) ([cf8a611](https://github.com/stephanejouve/palamede-chessboard/commit/cf8a611805a82e006f6d3a2d34a4a993a4d3d8e9))


### Bug Fixes

* **viewer:** the coach panel's numbers through num() ([#221](https://github.com/stephanejouve/palamede-chessboard/issues/221)) ([19d05cd](https://github.com/stephanejouve/palamede-chessboard/commit/19d05cd2314346d1a0ce4e65ce8b2268a4d34264))

## [0.18.2](https://github.com/stephanejouve/palamede-chessboard/compare/v0.18.1...v0.18.2) (2026-11-04)


### Bug Fixes

* **coach:** a waiting game waits for its live game, not for a delay ([#212](https://github.com/stephanejouve/palamede-chessboard/issues/212)) ([84ee3d6](https://github.com/stephanejouve/palamede-chessboard/commit/84ee3d62776d7596d5b63312a3743b4219cc3c65))
* **coach:** read stop between two games, not only between rounds ([#209](https://github.com/stephanejouve/palamede-chessboard/issues/209)) ([bf4c85d](https://github.com/stephanejouve/palamede-chessboard/commit/bf4c85d5fae66622497df9da18c4755344b9ab1e))
* **viewer:** refuse a depth outside 1..20 on /api/engine/live ([#211](https://github.com/stephanejouve/palamede-chessboard/issues/211)) ([3497ec7](https://github.com/stephanejouve/palamede-chessboard/commit/3497ec7058134b2bc35a029b4f2f6c16853af552))

## [0.18.1](https://github.com/stephanejouve/palamede-chessboard/compare/v0.18.0...v0.18.1) (2026-11-04)


### Bug Fixes

* **viewer:** the live evaluation goes through the engine guard, and is logged ([#207](https://github.com/stephanejouve/palamede-chessboard/issues/207)) ([10eb45b](https://github.com/stephanejouve/palamede-chessboard/commit/10eb45bd567e60cb1f76f2822e7905863b0b49df)), closes [#206](https://github.com/stephanejouve/palamede-chessboard/issues/206)

## [0.18.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.17.0...v0.18.0) (2026-11-04)


### Features

* **coach:** diagnose the finished games of humans, mistakes by motif ([#202](https://github.com/stephanejouve/palamede-chessboard/issues/202)) ([88a376d](https://github.com/stephanejouve/palamede-chessboard/commit/88a376d0bd6d65086325d5c62071531f39bb58db))
* **coach:** draw exercises from the diagnosed mistakes ([#203](https://github.com/stephanejouve/palamede-chessboard/issues/203)) ([887a5dd](https://github.com/stephanejouve/palamede-chessboard/commit/887a5dd1329cebad0d0c820d82267ea5e4164b89))
* **coach:** palamede-coach run, a round every interval ([#205](https://github.com/stephanejouve/palamede-chessboard/issues/205)) ([7435b0b](https://github.com/stephanejouve/palamede-chessboard/commit/7435b0bf63dec5ec2eacb6b3a9e2b8d91b047dcc))
* **coach:** play the exercises in the viewer, exo. reserved ([#204](https://github.com/stephanejouve/palamede-chessboard/issues/204)) ([e2d6f5b](https://github.com/stephanejouve/palamede-chessboard/commit/e2d6f5b1e4d7ddf01c1b013e64e783fae7b234d7))


### Bug Fixes

* **chessnut:** a coordinate takes the colour opposite to its square ([#184](https://github.com/stephanejouve/palamede-chessboard/issues/184)) ([03eeed5](https://github.com/stephanejouve/palamede-chessboard/commit/03eeed5ae357d8f6e941a8171863d81a40ba35c9))
* **chessnut:** a king held up while setting up again is not a resignation ([#179](https://github.com/stephanejouve/palamede-chessboard/issues/179)) ([#181](https://github.com/stephanejouve/palamede-chessboard/issues/181)) ([c3798c0](https://github.com/stephanejouve/palamede-chessboard/commit/c3798c0e6fe28f6b923a247022a963b8b38b63ce))
* **engine:** a move that mates is no mistake, a forced mate missed is said in moves ([#197](https://github.com/stephanejouve/palamede-chessboard/issues/197)) ([6969b49](https://github.com/stephanejouve/palamede-chessboard/commit/6969b49c95e7f86340f961bf54926de14a9a7a5f))
* **mcp:** refuse player names that cannot be player ids ([#196](https://github.com/stephanejouve/palamede-chessboard/issues/196)) ([a2adf3c](https://github.com/stephanejouve/palamede-chessboard/commit/a2adf3c1709b99e2d83ece0af41ae48057ccd70f))
* **pgn:** Termination says normal or time forfeit, the note stays a comment ([#200](https://github.com/stephanejouve/palamede-chessboard/issues/200)) ([35f5445](https://github.com/stephanejouve/palamede-chessboard/commit/35f544539aa826a830e0fa34b8338bd64a46f387))
* **pgn:** the time left after each move is written as [%clk] ([#201](https://github.com/stephanejouve/palamede-chessboard/issues/201)) ([7d0500d](https://github.com/stephanejouve/palamede-chessboard/commit/7d0500d616cd081e55eedf2e7bb51e2fbb74e95d))
* **pgn:** TimeControl in seconds, with a marker the reader trusts ([#199](https://github.com/stephanejouve/palamede-chessboard/issues/199)) ([49b57bd](https://github.com/stephanejouve/palamede-chessboard/commit/49b57bdc73c640829cdd6fd0e3776040fb3b2114))
* **players:** a bounded auth journal, observed off the event loop ([#65](https://github.com/stephanejouve/palamede-chessboard/issues/65)) ([#192](https://github.com/stephanejouve/palamede-chessboard/issues/192)) ([3639955](https://github.com/stephanejouve/palamede-chessboard/commit/3639955322555b96de530067d5dda4dd22f2ede8))
* **server:** no error said to a client carries a path of the server ([#107](https://github.com/stephanejouve/palamede-chessboard/issues/107)) ([#194](https://github.com/stephanejouve/palamede-chessboard/issues/194)) ([52ecb17](https://github.com/stephanejouve/palamede-chessboard/commit/52ecb174ca252b3c1923ded016ef914d2282311f))
* **state:** a PGN header value cannot forge other headers ([#128](https://github.com/stephanejouve/palamede-chessboard/issues/128)) ([#193](https://github.com/stephanejouve/palamede-chessboard/issues/193)) ([c6c0cc4](https://github.com/stephanejouve/palamede-chessboard/commit/c6c0cc4287e2530680d67459ea4a9c57ec03aa3d))


### Refactor

* **state:** move the PGN text out of chessboard_state into pgn_io ([#198](https://github.com/stephanejouve/palamede-chessboard/issues/198)) ([630c8f9](https://github.com/stephanejouve/palamede-chessboard/commit/630c8f90933c9ab522dfa26843b5f048b332542c))

## [0.17.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.16.0...v0.17.0) (2026-11-02)


### Features

* **chessnut:** the board follows the window's height, the balance beside the captures ([#173](https://github.com/stephanejouve/palamede-chessboard/issues/173)) ([#178](https://github.com/stephanejouve/palamede-chessboard/issues/178)) ([5f5fd0f](https://github.com/stephanejouve/palamede-chessboard/commit/5f5fd0fda2a287426474b5d639d44fe5624d2091))
* **chessnut:** the clocks, the captured pieces and the balance beside the moves ([#173](https://github.com/stephanejouve/palamede-chessboard/issues/173)) ([#174](https://github.com/stephanejouve/palamede-chessboard/issues/174)) ([2d4b31d](https://github.com/stephanejouve/palamede-chessboard/commit/2d4b31d4319a96f55636c9d25012ea1606ce53b1))
* **chessnut:** two rooks lifted for 5 s open a game against the default opponent ([#167](https://github.com/stephanejouve/palamede-chessboard/issues/167)) ([#170](https://github.com/stephanejouve/palamede-chessboard/issues/170)) ([dab7e4c](https://github.com/stephanejouve/palamede-chessboard/commit/dab7e4c117dc35ab67c2991947ae943aa5dc05c9))
* **clock:** relay hold, the board's player does not pay for setting the opponent's move ([#164](https://github.com/stephanejouve/palamede-chessboard/issues/164)) ([#166](https://github.com/stephanejouve/palamede-chessboard/issues/166)) ([63de0fe](https://github.com/stephanejouve/palamede-chessboard/commit/63de0fec5dcd154381106489c1572e21c0e82249))


### Bug Fixes

* **chessnut:** the balance tray stays under the board, the player's clock level with it ([#171](https://github.com/stephanejouve/palamede-chessboard/issues/171)) ([da88f32](https://github.com/stephanejouve/palamede-chessboard/commit/da88f32e8b87a4499fd32f794c3080fd9fe3184f))
* **clock:** the clocks in m:ss under a minute, viewer and Tablier alike ([#147](https://github.com/stephanejouve/palamede-chessboard/issues/147)) ([#165](https://github.com/stephanejouve/palamede-chessboard/issues/165)) ([af649b3](https://github.com/stephanejouve/palamede-chessboard/commit/af649b336d9dfa54fad498afc47729c90e921186))

## [0.16.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.15.0...v0.16.0) (2026-11-01)


### Features

* **chessnut:** « Échiquier » switch, board or mouse during the game ([#152](https://github.com/stephanejouve/palamede-chessboard/issues/152)) ([#163](https://github.com/stephanejouve/palamede-chessboard/issues/163)) ([c8b79e2](https://github.com/stephanejouve/palamede-chessboard/commit/c8b79e2a6bb1f8ae0f9644db536f4a7d19d79a60))
* **chessnut:** captured pieces in the side panel, balance under the board ([#155](https://github.com/stephanejouve/palamede-chessboard/issues/155)) ([#159](https://github.com/stephanejouve/palamede-chessboard/issues/159)) ([b11cd93](https://github.com/stephanejouve/palamede-chessboard/commit/b11cd93da153c1915de140ca8042372283c4f6f3))


### Bug Fixes

* **chessnut:** role="group" on the captures, --square on #captures alone ([#161](https://github.com/stephanejouve/palamede-chessboard/issues/161)) ([4bac2d5](https://github.com/stephanejouve/palamede-chessboard/commit/4bac2d5ae85cb2603a43f5eb52f046f7826cb43b))
* **clock:** Fischer increment before the first move (FIDE C.02.03 3.3.3) ([#162](https://github.com/stephanejouve/palamede-chessboard/issues/162)) ([8183dcf](https://github.com/stephanejouve/palamede-chessboard/commit/8183dcfb4157c09ac03f490708567dbf90355133))
* **clock:** only a player or the arbiter ends a game on time, and FIDE 6.9 ([#157](https://github.com/stephanejouve/palamede-chessboard/issues/157)) ([229e4e6](https://github.com/stephanejouve/palamede-chessboard/commit/229e4e6119206c7f4dd6ba18d92fd3b2c7471aaf))

## [0.15.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.14.0...v0.15.0) (2026-10-30)


### Features

* **chessnut:** the captured pieces in the tray, with the material balance ([#117](https://github.com/stephanejouve/palamede-chessboard/issues/117)) ([#146](https://github.com/stephanejouve/palamede-chessboard/issues/146)) ([47fda79](https://github.com/stephanejouve/palamede-chessboard/commit/47fda794dc149f6d99a61f115aafe83cfea0ba20))
* **chessnut:** the promotion picked on the square reached, as on lichess ([#150](https://github.com/stephanejouve/palamede-chessboard/issues/150)) ([#153](https://github.com/stephanejouve/palamede-chessboard/issues/153)) ([3365913](https://github.com/stephanejouve/palamede-chessboard/commit/33659133adcfd492268ac61291408a98944b97e4))


### Bug Fixes

* **chessnut:** captured pieces from the game's start position, one piece per kind with ×N ([#154](https://github.com/stephanejouve/palamede-chessboard/issues/154)) ([8792f4c](https://github.com/stephanejouve/palamede-chessboard/commit/8792f4c8d0da6226435e4461331cba3d040e0baa))

## [0.14.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.13.0...v0.14.0) (2026-10-30)


### Features

* **chessnut:** the actions in the window's menus, the name selectable, ⇅ ([#141](https://github.com/stephanejouve/palamede-chessboard/issues/141)) ([c14a7ff](https://github.com/stephanejouve/palamede-chessboard/commit/c14a7ffd27c4a5c056d6b6fcf9a3d31e4f50e611))
* **chessnut:** the clocks as compact faces level with the board ([#135](https://github.com/stephanejouve/palamede-chessboard/issues/135)) ([#144](https://github.com/stephanejouve/palamede-chessboard/issues/144)) ([fdfc404](https://github.com/stephanejouve/palamede-chessboard/commit/fdfc4048a6f45e170f597756b190019f5e3cbcfe))


### Bug Fixes

* **chessnut:** the lit clock face amber in the light theme, the lit red a token ([#145](https://github.com/stephanejouve/palamede-chessboard/issues/145)) ([2f96399](https://github.com/stephanejouve/palamede-chessboard/commit/2f96399136434fd8590fc95dacc9f58003e66f12))

## [0.13.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.12.0...v0.13.0) (2026-10-29)


### Features

* **chessnut:** copy the game's name, and its PGN to copy or save ([#137](https://github.com/stephanejouve/palamede-chessboard/issues/137)) ([5c00cc6](https://github.com/stephanejouve/palamede-chessboard/commit/5c00cc6bce43108d732b4a1f6d8fb6f9a5c01a51))
* **chessnut:** the two clocks in the window, read from the viewer ([#139](https://github.com/stephanejouve/palamede-chessboard/issues/139)) ([6a258b7](https://github.com/stephanejouve/palamede-chessboard/commit/6a258b7668181fcfd5434f598191eb37482b0093))
* **clock:** the clock runs on every move path, Tablier games start on the first move ([#136](https://github.com/stephanejouve/palamede-chessboard/issues/136)) ([171e1c3](https://github.com/stephanejouve/palamede-chessboard/commit/171e1c345c425d27870c049341b118bf51ac80ff))

## [0.12.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.11.0...v0.12.0) (2026-10-29)


### Features

* **chessnut:** the setup in a tray under the board, by colour then type of piece ([#125](https://github.com/stephanejouve/palamede-chessboard/issues/125)) ([b899ca3](https://github.com/stephanejouve/palamede-chessboard/commit/b899ca3230a8d8373669f522067f20812baa92df))
* **maia:** the Maia bot, lc0 and the Maia 1 weights in an image of its own ([#131](https://github.com/stephanejouve/palamede-chessboard/issues/131)) ([eadc348](https://github.com/stephanejouve/palamede-chessboard/commit/eadc3484a50f760bbf9898cd4e9ee3f35bff694c))

## [0.11.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.10.0...v0.11.0) (2026-10-29)


### Features

* **chessnut:** launch Tablier without --game nor --color, through GET /api/me ([#90](https://github.com/stephanejouve/palamede-chessboard/issues/90)) ([b41191a](https://github.com/stephanejouve/palamede-chessboard/commit/b41191a420477c7848ba2cce65c26fc757e614c4))
* **viewer:** POST /api/games, an unrated game opened by a player's token ([#126](https://github.com/stephanejouve/palamede-chessboard/issues/126)) ([6810e62](https://github.com/stephanejouve/palamede-chessboard/commit/6810e62366c25f0935a0bae5fb74fe35063b5a84))

## [0.10.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.9.0...v0.10.0) (2026-10-28)


### Features

* **chessnut:** « Fichier ▸ Ouvrir », another game of the player in the same window ([#121](https://github.com/stephanejouve/palamede-chessboard/issues/121)) ([6e5fd0a](https://github.com/stephanejouve/palamede-chessboard/commit/6e5fd0a990efdec513f518a9cbd0a7f635a4933a))
* **chessnut:** a per-user settings file for the viewer, the token file and the transport ([#124](https://github.com/stephanejouve/palamede-chessboard/issues/124)) ([72e16e6](https://github.com/stephanejouve/palamede-chessboard/commit/72e16e6b47bf3cc54490fc6be54445fb3eadd129))
* **chessnut:** red LED dots for squares to fix, FEN copy, text selection ([#118](https://github.com/stephanejouve/palamede-chessboard/issues/118)) ([00af6f4](https://github.com/stephanejouve/palamede-chessboard/commit/00af6f4891a4d8913323f38393930120690a6b49))
* **chessnut:** the board setup in piece symbols on colour chips ([#115](https://github.com/stephanejouve/palamede-chessboard/issues/115)) ([e89f276](https://github.com/stephanejouve/palamede-chessboard/commit/e89f276f002fefba636cdf555e2fba5ca6b3d430))
* **chessnut:** the move list in aligned columns, number, White, Black ([#120](https://github.com/stephanejouve/palamede-chessboard/issues/120)) ([db28b05](https://github.com/stephanejouve/palamede-chessboard/commit/db28b054bd8011fc1b73974100b1a274f83a4b2e))


### Bug Fixes

* **chessnut:** « Retirer » before « Poser », a black piece in the setup test ([#116](https://github.com/stephanejouve/palamede-chessboard/issues/116)) ([6b24938](https://github.com/stephanejouve/palamede-chessboard/commit/6b249381f04f0c2f8d35fb17f55bd195c7435cb3))
* **chessnut:** reopen a stopped game, and close the window after any opening ([#123](https://github.com/stephanejouve/palamede-chessboard/issues/123)) ([d082432](https://github.com/stephanejouve/palamede-chessboard/commit/d08243286b357f63b86f3e327cc39baebe0942c0))
* **chessnut:** the board light is grey once a finished game's bridge stops ([#113](https://github.com/stephanejouve/palamede-chessboard/issues/113)) ([e47d881](https://github.com/stephanejouve/palamede-chessboard/commit/e47d88176fb7754b8b1bc9b8ac27e5eb7762148a))
* **chessnut:** the move list numbered from the game, not from « 1. » ([#119](https://github.com/stephanejouve/palamede-chessboard/issues/119)) ([229992d](https://github.com/stephanejouve/palamede-chessboard/commit/229992d6278e67a2e9e8c376b22b9cff190acc58))


### Tests

* **chessnut:** opening a game keeps the board and its transport ([#122](https://github.com/stephanejouve/palamede-chessboard/issues/122)) ([f508088](https://github.com/stephanejouve/palamede-chessboard/commit/f50808890a45d60fdeb494c8e1f244f276477906))

## [0.9.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.8.0...v0.9.0) (2026-10-28)


### Features

* **chessnut:** --transport auto, the cable when plugged in, Bluetooth otherwise ([#111](https://github.com/stephanejouve/palamede-chessboard/issues/111)) ([0d1ebd5](https://github.com/stephanejouve/palamede-chessboard/commit/0d1ebd52195376aad2420dacb7d9d6a10fc4b85d))
* **chessnut:** button to flip the board in the app ([#101](https://github.com/stephanejouve/palamede-chessboard/issues/101)) ([e636968](https://github.com/stephanejouve/palamede-chessboard/commit/e6369688f1e3780668f1201efe4f60cb33c3808c))
* **chessnut:** play with the mouse in the app, without a board ([#97](https://github.com/stephanejouve/palamede-chessboard/issues/97)) ([09c5346](https://github.com/stephanejouve/palamede-chessboard/commit/09c5346cea6da736d4208b49a5a2d4c5ff07e35a))
* **chessnut:** reach the board over its USB cable, --transport usb ([#108](https://github.com/stephanejouve/palamede-chessboard/issues/108)) ([799cb08](https://github.com/stephanejouve/palamede-chessboard/commit/799cb0828a5f84c217aba1e10ba8fe7294910261))
* **chessnut:** read-only app window for the bridge ([#87](https://github.com/stephanejouve/palamede-chessboard/issues/87)) ([48bff6b](https://github.com/stephanejouve/palamede-chessboard/commit/48bff6be68d9868cec016fa965a5e893c84a7446))
* **chessnut:** the board light says the link and its trouble ([#112](https://github.com/stephanejouve/palamede-chessboard/issues/112)) ([6da9deb](https://github.com/stephanejouve/palamede-chessboard/commit/6da9debc655f8986ccb450db67774bb9eb5c0615))
* **chessnut:** token light in the app, checked at launch ([#106](https://github.com/stephanejouve/palamede-chessboard/issues/106)) ([7b46a1d](https://github.com/stephanejouve/palamede-chessboard/commit/7b46a1d888067c6a27fd9044b2775c63c6fc9450))
* **viewer:** GET /api/games/{id}/seat, the token's player and side ([#102](https://github.com/stephanejouve/palamede-chessboard/issues/102)) ([3f407a6](https://github.com/stephanejouve/palamede-chessboard/commit/3f407a6e3547ce5c7e72e3e86eeb633397d0b49a))


### Bug Fixes

* **chessnut:** plainer page messages, after the USB smoke ([#109](https://github.com/stephanejouve/palamede-chessboard/issues/109)) ([43fbfc7](https://github.com/stephanejouve/palamede-chessboard/commit/43fbfc7452617bd688e264bf4df30964af02cae1))
* **chessnut:** token file check on Windows ([#88](https://github.com/stephanejouve/palamede-chessboard/issues/88)) ([fcd4f97](https://github.com/stephanejouve/palamede-chessboard/commit/fcd4f97ee10df80f6e71b346e1288710ec933823))
* **viewer:** a missing game's 404 names the game, not the PGN path ([#105](https://github.com/stephanejouve/palamede-chessboard/issues/105)) ([a0c43a3](https://github.com/stephanejouve/palamede-chessboard/commit/a0c43a395e2ee8ce5e5ddb8238a058fb333aa7a8))

## [0.8.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.7.0...v0.8.0) (2026-10-26)


### Features

* **chessnut:** FEN at the ready sweep, resignation retried once the stream is back ([#77](https://github.com/stephanejouve/palamede-chessboard/issues/77)) ([ed3ef27](https://github.com/stephanejouve/palamede-chessboard/commit/ed3ef273f7d702756697550782eb38d134e38002))
* **chessnut:** log the move relayed on the board, SAN next to UCI ([#79](https://github.com/stephanejouve/palamede-chessboard/issues/79)) ([0831b99](https://github.com/stephanejouve/palamede-chessboard/commit/0831b99d633490f07fe838aeb812f5ec4b28bf02))
* **chessnut:** own package, ready sweep, resignation by lifting the king, dark board at the end ([#75](https://github.com/stephanejouve/palamede-chessboard/issues/75)) ([dee705a](https://github.com/stephanejouve/palamede-chessboard/commit/dee705a3d7e30eb58f1b085b04f2adbfb28a55f6))
* **viewer:** flip the board, Black at the bottom for the black player ([#86](https://github.com/stephanejouve/palamede-chessboard/issues/86)) ([230defe](https://github.com/stephanejouve/palamede-chessboard/commit/230defe152122c76abc9277d0c703b2396c20c79))

## [0.7.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.6.3...v0.7.0) (2026-10-24)


### Features

* **chessnut:** Bluetooth LE bridge between a Chessnut Air+ and a viewer game ([#71](https://github.com/stephanejouve/palamede-chessboard/issues/71)) ([643890c](https://github.com/stephanejouve/palamede-chessboard/commit/643890c15f97706da4b189d79e70292fb7ecc510))
* **viewer:** resignation with the player's token, POST /api/games/&lt;id&gt;/resign ([#73](https://github.com/stephanejouve/palamede-chessboard/issues/73)) ([60f6960](https://github.com/stephanejouve/palamede-chessboard/commit/60f69602850eb02b640aa6246342f73e3fa61855))

## [0.6.3](https://github.com/stephanejouve/palamede-chessboard/compare/v0.6.2...v0.6.3) (2026-10-21)


### Bug Fixes

* **viewer:** un coup refusé ne bloque plus les coups suivants ([#70](https://github.com/stephanejouve/palamede-chessboard/issues/70)) ([0bad5fc](https://github.com/stephanejouve/palamede-chessboard/commit/0bad5fcfe1f5fc59988ff489ebcb03f1c5cb3b85))
* **viewer:** vider les bornes du plateau au début de chaque geste ([#68](https://github.com/stephanejouve/palamede-chessboard/issues/68)) ([a617156](https://github.com/stephanejouve/palamede-chessboard/commit/a617156409ce913701444cbc6e5ed903b23322b8))

## [0.6.2](https://github.com/stephanejouve/palamede-chessboard/compare/v0.6.1...v0.6.2) (2026-10-20)


### Bug Fixes

* **viewer:** Content-Security-Policy sur la page ([#63](https://github.com/stephanejouve/palamede-chessboard/issues/63)) ([4a0f893](https://github.com/stephanejouve/palamede-chessboard/commit/4a0f893e5f6597f4011eb17b72f242cb6083c788))
* **viewer:** le drag&drop du plateau fonctionne enfin ([#64](https://github.com/stephanejouve/palamede-chessboard/issues/64)) ([e13ceb8](https://github.com/stephanejouve/palamede-chessboard/commit/e13ceb818eb0610204e6f2c68d1fcf4926b53225))

## [0.6.1](https://github.com/stephanejouve/palamede-chessboard/compare/v0.6.0...v0.6.1) (2026-10-20)


### Bug Fixes

* **viewer:** embarquer chessground au lieu du CDN ([#60](https://github.com/stephanejouve/palamede-chessboard/issues/60)) ([a3d52a6](https://github.com/stephanejouve/palamede-chessboard/commit/a3d52a618e6f917b3f1c917a92e18ff74dd58346))

## [0.6.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.5.0...v0.6.0) (2026-10-20)


### Features

* **players:** mode observation de l'authentification ([#55](https://github.com/stephanejouve/palamede-chessboard/issues/55)) ([7d045b4](https://github.com/stephanejouve/palamede-chessboard/commit/7d045b4b64310a6893d395cbb4f6529ad0f850ac))
* **players:** registre natif des joueurs et jetons d'API ([#54](https://github.com/stephanejouve/palamede-chessboard/issues/54)) ([613a2e3](https://github.com/stephanejouve/palamede-chessboard/commit/613a2e333553031512210eb01d01a61ca6eea902))
* **viewer:** favicon cavalier sur case bicolore ([#56](https://github.com/stephanejouve/palamede-chessboard/issues/56)) ([a3f9f2f](https://github.com/stephanejouve/palamede-chessboard/commit/a3f9f2fff4d093d33cbe889eb48cc1140feb3a2e))
* **viewer:** un coup joué depuis le viewer exige le jeton du joueur au trait ([#58](https://github.com/stephanejouve/palamede-chessboard/issues/58)) ([4122e5b](https://github.com/stephanejouve/palamede-chessboard/commit/4122e5b0d33d4cc7776745dac7d1ea2d0d677d33))

## [0.5.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.4.0...v0.5.0) (2026-10-20)


### Features

* **viewer:** sélecteur de parties paginé, filtrable, sans rechargement global ([#52](https://github.com/stephanejouve/palamede-chessboard/issues/52)) ([21929a3](https://github.com/stephanejouve/palamede-chessboard/commit/21929a369a42feeea74548e6ad7fee86b5c35305)), closes [#46](https://github.com/stephanejouve/palamede-chessboard/issues/46)


### Bug Fixes

* corrections de [#46](https://github.com/stephanejouve/palamede-chessboard/issues/46) (pendule, game_id, garde moteur, fsync) ([#47](https://github.com/stephanejouve/palamede-chessboard/issues/47)) ([21ff75b](https://github.com/stephanejouve/palamede-chessboard/commit/21ff75b974a818229ba237852e3cb7ada56dbc52))
* **lessons:** suivis de [#46](https://github.com/stephanejouve/palamede-chessboard/issues/46) sur le carnet de leçons ([#49](https://github.com/stephanejouve/palamede-chessboard/issues/49)) ([34874a3](https://github.com/stephanejouve/palamede-chessboard/commit/34874a39c0f86ce78852f565401f4efda8f43f11))
* **lessons:** un PGN illisible fait sauter l'analyse, sans repli sur le .md ([#53](https://github.com/stephanejouve/palamede-chessboard/issues/53)) ([47e2bcc](https://github.com/stephanejouve/palamede-chessboard/commit/47e2bcc6441addb4068e2ad442ea63096ae1fdc9)), closes [#46](https://github.com/stephanejouve/palamede-chessboard/issues/46)


### Refactor

* **mcp:** découper _mcp_tool_schemas par famille d'outils, seuils vérifiés en CI ([#50](https://github.com/stephanejouve/palamede-chessboard/issues/50)) ([5cdcb44](https://github.com/stephanejouve/palamede-chessboard/commit/5cdcb4444706eac8c38afda080535fd3bd5a3fa8)), closes [#46](https://github.com/stephanejouve/palamede-chessboard/issues/46)
* **viewer:** découper le template en includes (861 → 78 lignes) ([#51](https://github.com/stephanejouve/palamede-chessboard/issues/51)) ([b97eef7](https://github.com/stephanejouve/palamede-chessboard/commit/b97eef736ad9323a50f9d63c4973e081dea50880)), closes [#46](https://github.com/stephanejouve/palamede-chessboard/issues/46)

## [0.4.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.3.0...v0.4.0) (2026-10-20)


### Features

* préférence max_concurrent par joueur pour le matchmaking ([#40](https://github.com/stephanejouve/palamede-chessboard/issues/40)) ([57762bb](https://github.com/stephanejouve/palamede-chessboard/commit/57762bb278921264c5dca01985e158c3af0cbf3c))


### Bug Fixes

* **prefs:** normaliser les clés joueur à la lecture des préférences ([#42](https://github.com/stephanejouve/palamede-chessboard/issues/42)) ([b933737](https://github.com/stephanejouve/palamede-chessboard/commit/b933737f9a76112f21db93cce21faa205c489c33))
* **viewer:** partir de la position de départ de la partie, pas de la position standard ([#44](https://github.com/stephanejouve/palamede-chessboard/issues/44)) ([abf21a5](https://github.com/stephanejouve/palamede-chessboard/commit/abf21a54f44a45a1f0d168e5811d06dcbe8b3257)), closes [#43](https://github.com/stephanejouve/palamede-chessboard/issues/43)

## [0.3.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.2.0...v0.3.0) (2026-10-20)


### Features

* **mcp:** paramètre rated dans chess_create_game, parties non classées hors matchmaking ([#33](https://github.com/stephanejouve/palamede-chessboard/issues/33)) ([a9649ba](https://github.com/stephanejouve/palamede-chessboard/commit/a9649baee12e42682600ce11a450871917338a33))
* **mcp:** paramètre rated dans chess_create_game, parties non classées hors matchmaking ([#35](https://github.com/stephanejouve/palamede-chessboard/issues/35)) ([8999021](https://github.com/stephanejouve/palamede-chessboard/commit/899902171b99e77f5d7407adf2be0b27e59d932c))


### Bug Fixes

* **state:** persister starting_fen (SetUp/FEN) et numéroter les coups depuis la position de départ ([#36](https://github.com/stephanejouve/palamede-chessboard/issues/36)) ([61cea6c](https://github.com/stephanejouve/palamede-chessboard/commit/61cea6c469b6a9553b2cdde2dfcfd95a21c34874))
* **state:** persister starting_fen et numéroter les coups depuis la position de départ ([#37](https://github.com/stephanejouve/palamede-chessboard/issues/37)) ([04ffc97](https://github.com/stephanejouve/palamede-chessboard/commit/04ffc97091849a9348956dce2d0d94d8f0cba927))

## [0.2.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.1.0...v0.2.0) (2026-10-19)


### Features

* **docker:** maquette conteneurisée, MCP Streamable HTTP sans état et viewer (BT-008) ([#31](https://github.com/stephanejouve/palamede-chessboard/issues/31)) ([8607a73](https://github.com/stephanejouve/palamede-chessboard/commit/8607a7312f9972e7d5a5ed1b37dd5d2631b6d4a3))

## [0.1.0](https://github.com/stephanejouve/palamede-chessboard/compare/v0.0.1...v0.1.0) (2026-10-11)


### Features

* **lessons:** carnet cumulé des sections Leçons (V3, closes [#11](https://github.com/stephanejouve/palamede-chessboard/issues/11)) ([200b955](https://github.com/stephanejouve/palamede-chessboard/commit/200b95516df1d57e61adee173d87c37945f40f74))
* **lessons:** carnet cumulé des sections Leçons (V3, closes [#11](https://github.com/stephanejouve/palamede-chessboard/issues/11)) ([7e19dc2](https://github.com/stephanejouve/palamede-chessboard/commit/7e19dc259207d3af9b34750e6920922cbe92ea96))
* **phase-0:** skeleton projet + CI 3 jobs ([cb88afc](https://github.com/stephanejouve/palamede-chessboard/commit/cb88afc3c21b05c79320b9852dee72150582dfef))
* **phase-0:** skeleton projet + CI 3 jobs ([e593ecc](https://github.com/stephanejouve/palamede-chessboard/commit/e593eccf17ed11eb3de8072a75905f16a3537ddc))
* **release:** auto-bump via release-please (pattern pilote cross-repos) ([b826bdd](https://github.com/stephanejouve/palamede-chessboard/commit/b826bdd36c6d5ded782e3d59005c94a70f6385ad))


### Bug Fixes

* **#14:** ruff format test_pgn_scan.py ([90ea44f](https://github.com/stephanejouve/palamede-chessboard/commit/90ea44f9ba08da24ebc68d976bc415db1fc2b0cb))
* **#14:** unify GAMES_DIR through palamede_chessboard.paths ([7061abf](https://github.com/stephanejouve/palamede-chessboard/commit/7061abfa3abf31fa6d8bfafdd2860b6f821c2d1b))
* **#14:** unify GAMES_DIR through palamede_chessboard.paths (prérequis BT-008) ([0adf2d1](https://github.com/stephanejouve/palamede-chessboard/commit/0adf2d137efdba6caf438750a668c6c7cfe5cc15))
* **engine-guard:** fermer le contournement game_id fantôme ([#19](https://github.com/stephanejouve/palamede-chessboard/issues/19)) ([0c1ce83](https://github.com/stephanejouve/palamede-chessboard/commit/0c1ce839fc8c3b2057fe9fe26be07d812f2d0d0a))
* **engine-guard:** fermer le contournement game_id fantôme ([#19](https://github.com/stephanejouve/palamede-chessboard/issues/19)) ([74a42d3](https://github.com/stephanejouve/palamede-chessboard/commit/74a42d328c410fd2d5048cd1eea643e8f8011c20))
* **engine-guard:** fermer le contournement game_id fantôme ([#19](https://github.com/stephanejouve/palamede-chessboard/issues/19)) ([c397614](https://github.com/stephanejouve/palamede-chessboard/commit/c3976149cc4fd0556588c52db6d7c3c639264e4b))
* **engine-guard:** fermer le contournement game_id fantôme ([#19](https://github.com/stephanejouve/palamede-chessboard/issues/19)) ([02543c3](https://github.com/stephanejouve/palamede-chessboard/commit/02543c326c15725e86b12fcb137a27696a4412a9))
* **phase-0:** nits CD review [#1](https://github.com/stephanejouve/palamede-chessboard/issues/1) ([e199c8a](https://github.com/stephanejouve/palamede-chessboard/commit/e199c8a301450bd84f06a2e0925fee43b4bec54a))


### Refactor

* **bt-001:** extraction chessboard_state + chessboard_clock ([f1575b2](https://github.com/stephanejouve/palamede-chessboard/commit/f1575b274ce5e1cd7f7426fe726f9f40a76e8dd9))
* **bt-001:** extraction chessboard_state + chessboard_clock ([85c6ac8](https://github.com/stephanejouve/palamede-chessboard/commit/85c6ac8170856e8059d6a75baf276010d5a47449))
* **bt-001:** extraction chessboard_state + chessboard_clock ([c4eaadf](https://github.com/stephanejouve/palamede-chessboard/commit/c4eaadf8414631f86c55f8faff3cdcc6b52e0b8d))
* **bt-001:** extraction chessboard_state + chessboard_clock ([94508db](https://github.com/stephanejouve/palamede-chessboard/commit/94508dbd7a181a6b0dc85f387317640ada0d87f2))
* **bt-001:** extraction chessboard_state + chessboard_clock ([9a6eb14](https://github.com/stephanejouve/palamede-chessboard/commit/9a6eb14d453c52f1ce5afaed9157398bc25d54b9))
* **bt-002:** extraction chessboard_engine (M2 Stockfish) ([aa0d66b](https://github.com/stephanejouve/palamede-chessboard/commit/aa0d66b34a21dd50161eb0a7e5926900f644212b))
* **bt-002:** extraction chessboard_engine (M2 Stockfish) ([cc9f7f7](https://github.com/stephanejouve/palamede-chessboard/commit/cc9f7f7cc0f3132c68e255054e97079368a54551))
* **bt-002:** extraction chessboard_engine (M2 Stockfish) ([1ea8c6d](https://github.com/stephanejouve/palamede-chessboard/commit/1ea8c6df2b028267ae76e803443fab6bb2c8b954))
* **bt-003:** extraction chess_arbiter + chess_engine_guard ([63b9013](https://github.com/stephanejouve/palamede-chessboard/commit/63b9013c696ff6de472bb9bb49522d327ae14f5a))
* **bt-003:** extraction chess_arbiter + chess_engine_guard ([3a329b1](https://github.com/stephanejouve/palamede-chessboard/commit/3a329b18140edb9e5cf79eb99d44547e3412adc3))
* **bt-003:** extraction chess_arbiter + chess_engine_guard ([8161305](https://github.com/stephanejouve/palamede-chessboard/commit/8161305c6a53de71f431510ef5b020214c27b9fa))
* **bt-003:** extraction chess_arbiter + chess_engine_guard ([4f5b8cd](https://github.com/stephanejouve/palamede-chessboard/commit/4f5b8cd1c6d66e2f87355a76848b2fc93ebf02fa))
* **bt-003:** extraction chess_arbiter + chess_engine_guard ([e049331](https://github.com/stephanejouve/palamede-chessboard/commit/e0493316d68b773abb803e681bd48fd54b79eabf))
* **bt-005:** extraction chess_arbiter_daemon (M5) + install LaunchAgent ([988f67a](https://github.com/stephanejouve/palamede-chessboard/commit/988f67acf6343842a5d15c58b40f4e18426c08d5))
* **bt-005:** extraction chess_arbiter_daemon (M5) + install LaunchAgent ([d87b76d](https://github.com/stephanejouve/palamede-chessboard/commit/d87b76d14a02d7fa5dc275175f0c8a05cc2459f5))
* **bt-005:** extraction chess_arbiter_daemon (M5) + install LaunchAgent ([ff1a70c](https://github.com/stephanejouve/palamede-chessboard/commit/ff1a70c15add534d00123b087d97ccecd57d2708))
* **bt-005:** extraction chess_arbiter_daemon (M5) + install LaunchAgent ([879fc46](https://github.com/stephanejouve/palamede-chessboard/commit/879fc4602100dd74d3f80e74fcc7a1dfb6cebf0d))
* **bt-005:** extraction chess_arbiter_daemon (M5) + install LaunchAgent ([33225e7](https://github.com/stephanejouve/palamede-chessboard/commit/33225e72f32d29ba9ce3f2e62290f58f70d54532))
* **bt-005:** extraction chess_arbiter_daemon (M5) + install LaunchAgent ([6f48bca](https://github.com/stephanejouve/palamede-chessboard/commit/6f48bcaa92b97e1b6121e0c62cb0fe43fe8efffa))
* **bt-005:** process_message split ≤80l + raccord MCP server entry point ([10d743f](https://github.com/stephanejouve/palamede-chessboard/commit/10d743fe6cdf196af9c9b94b7d498dae7e6a1ea4))
* **bt-005:** process_message split ≤80l + raccord MCP server entry point ([6671d4c](https://github.com/stephanejouve/palamede-chessboard/commit/6671d4c0b2dc00bbac49f635bec8d61e424d59a3))
* **bt-005:** process_message split ≤80l + raccord MCP server entry point ([2ff4026](https://github.com/stephanejouve/palamede-chessboard/commit/2ff4026a652cacd0ba9a5cac62feeb2a1f860f05))
* **bt-006:** extraction chess_elo (V1) ([05c419d](https://github.com/stephanejouve/palamede-chessboard/commit/05c419d968029b454940e8887b10d07af633164c))
* **bt-006:** extraction chess_elo (V1) ([47e7ce3](https://github.com/stephanejouve/palamede-chessboard/commit/47e7ce301900c6b32e282e454d17d5d1bbc4ac44))
* **bt-006:** extraction chess_elo (V1) ([dd32220](https://github.com/stephanejouve/palamede-chessboard/commit/dd322209c1b0257f9b5fbe72f3fd43b10bd3ffcc))
* **bt-006:** extraction chess_matchmaking (V2) ([3b8a45d](https://github.com/stephanejouve/palamede-chessboard/commit/3b8a45db60053412c081068164e460daf234e89d))
* **bt-006:** extraction chess_matchmaking (V2) ([540ffd2](https://github.com/stephanejouve/palamede-chessboard/commit/540ffd234ecac28dca85a7e18f550b03cbc0b89b))
* **bt-006:** extraction chess_matchmaking (V2) ([b19ff75](https://github.com/stephanejouve/palamede-chessboard/commit/b19ff75d3063bed05de0a8dcc01e73c9298bcf3a))
* **bt-007:** viewer split APIRouter par domaine + CLIs + template ([784a199](https://github.com/stephanejouve/palamede-chessboard/commit/784a19996b2f1aab5b455b7699f18facdbfe7815))
* **bt-007:** viewer split APIRouter par domaine + CLIs + template ([2e170a8](https://github.com/stephanejouve/palamede-chessboard/commit/2e170a89c1079410076c754ef3851363f6dc14fe))
* **bt-007:** viewer split APIRouter par domaine + CLIs + template ([b9b5188](https://github.com/stephanejouve/palamede-chessboard/commit/b9b5188b6827d313c9f47cf5ea7ee52e151a73c3))
* **bt-007:** viewer split APIRouter par domaine + CLIs + template ([555d5e5](https://github.com/stephanejouve/palamede-chessboard/commit/555d5e5baa985846fefe0f453af81488cc9bdb11))


### Tests

* **mcp:** split test_mcp_chessboard_server.py 1471l → 9 modules ≤303l ([5afeba1](https://github.com/stephanejouve/palamede-chessboard/commit/5afeba17a902f7a936c81bec9574145f764d4342))
* **mcp:** split test_mcp_chessboard_server.py 1471l → 9 modules ≤303l ([7abeb72](https://github.com/stephanejouve/palamede-chessboard/commit/7abeb72acd05adbe5920b4b15aff2641bc382d82))
* **viewer:** split test_chessboard_viewer.py 785l → 6 modules ≤193l ([fcaedd4](https://github.com/stephanejouve/palamede-chessboard/commit/fcaedd4fb0eac016b8254699f35e828a768c691e))
* **viewer:** split test_chessboard_viewer.py 785l → 6 modules ≤193l ([94746b4](https://github.com/stephanejouve/palamede-chessboard/commit/94746b43ee132ca95a73d606ac6b972eab5c8665))
