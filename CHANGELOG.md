# Changelog

## [1.21.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.20.4...1.21.0) (2027-01-02)

### Features

* the Tears of the Kingdom map follows Link live while you play (TotK Recomp 0.6.0) ([c74e447](https://github.com/coenraadhuman/hyrule-progress/commit/c74e44765243df4d1c2507b00f8ed41c315d69760ac478abfb198c47dc2b40df))

### Code Refactoring

* the live position client moves to core, ready for Tears of the Kingdom ([b7ea88e](https://github.com/coenraadhuman/hyrule-progress/commit/b7ea88e54972aaac8372ff03e8c1e38a5c62f91fd826b46b3391af451c120d99)), closes [#2](https://github.com/coenraadhuman/hyrule-progress/issues/2)

## [1.20.4](https://github.com/coenraadhuman/hyrule-progress/compare/1.20.3...1.20.4) (2026-12-27)

### Performance Improvements

* opening the page again reuses the browser's copy of its script and map data ([4d6a05f](https://github.com/coenraadhuman/hyrule-progress/commit/4d6a05f375145df706644105e210e12db8c1910ddcfd35c44ed0747056f93f8c))

### Tests

* the tab tests start from empty lists, not another test file's ([c0e1aae](https://github.com/coenraadhuman/hyrule-progress/commit/c0e1aae998137370f36a8535f4a1682374d3e2a07428f978be6208123f0a834b))

## [1.20.3](https://github.com/coenraadhuman/hyrule-progress/compare/1.20.2...1.20.3) (2026-12-27)

### Performance Improvements

* zooming in no longer fetches map tiles your towers have not uncovered ([cda5b4b](https://github.com/coenraadhuman/hyrule-progress/commit/cda5b4b4e9ed7f0d363a280df3bd46544ccf031b028432fc80d27400db3ca62a))

### Tests

* the tab tests look only at the tab they built ([4de2506](https://github.com/coenraadhuman/hyrule-progress/commit/4de25068af9d122bb3d43f6fe683aa3fe82cf734eb401f3f111eb40dde47e16e))

## [1.20.2](https://github.com/coenraadhuman/hyrule-progress/compare/1.20.1...1.20.2) (2026-12-27)

### Performance Improvements

* the page opens without building the Quests and Armor lists you are not looking at ([698a43a](https://github.com/coenraadhuman/hyrule-progress/commit/698a43a26967cf81fdadf168ec77583da79ba6b92ddaa8ef97269b34ae38677f))

## [1.20.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.20.0...1.20.1) (2026-12-27)

### Performance Improvements

* the map's progress shows sooner, and lighting the Depths no longer holds the page ([6ae3c77](https://github.com/coenraadhuman/hyrule-progress/commit/6ae3c77cc9f8b1f1da81093d63994360f0d4e67a6de2b99c3fcab31539362c5c))

### Documentation

* benchmark 1.20.0 against both original apps on a faster machine ([d93ee84](https://github.com/coenraadhuman/hyrule-progress/commit/d93ee84bebbcf95f061430f586de52d3062bcc8834dbe7e3001e4f3cbfd5cacc))

## [1.20.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.19.1...1.20.0) (2026-12-26)

### Features

* the Depths stay dark beyond the Lightroots you have lit ([671f95f](https://github.com/coenraadhuman/hyrule-progress/commit/671f95f3940b3cb4882d5a73d1d0528def1aa7eebdebff296bcd9776089068b0))

## [1.19.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.19.0...1.19.1) (2026-12-26)

### Bug Fixes

* a first start no longer pins the quests you have started on the map ([c7b4c87](https://github.com/coenraadhuman/hyrule-progress/commit/c7b4c87ef79fcb2b362b87cdcbbd38252ca3327f51358d2edd9ab3c9df7e7243))

### Code Refactoring

* both games share their Hinox, Stone Talus and Molduga legend rows ([ca1dd3e](https://github.com/coenraadhuman/hyrule-progress/commit/ca1dd3eb311df8f371b228a96de43c86b1c4841b9226d7d742f46ff6f1795230))

## [1.19.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.18.0...1.19.0) (2026-12-26)

### Features

* on a phone held upright, a marker's popup opens as a sheet from the bottom ([16cacd6](https://github.com/coenraadhuman/hyrule-progress/commit/16cacd6ec1cb5972231aa90f7addc06ac2295de73c0ab3f991a3a1f6117ed8d4))

## [1.18.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.17.4...1.18.0) (2026-12-25)

### Features

* on a phone held upright, the panel is a sheet you pull up from the bottom ([5a8db7e](https://github.com/coenraadhuman/hyrule-progress/commit/5a8db7e243a6899f103abba2bc5075f5ae45381a33dd6ab840e4e5aae3216809))

### Tests

* the page's tests no longer try to reach an app that isn't there ([9830846](https://github.com/coenraadhuman/hyrule-progress/commit/9830846a97c1624c8a471dd156b1b46c0a86ab1629eb973614ca9079e5919a8b))

## [1.17.4](https://github.com/coenraadhuman/hyrule-progress/compare/1.17.3...1.17.4) (2026-12-25)

### Bug Fixes

* with Hide Loot on, the legend no longer shows which chests are armor chests ([c83d845](https://github.com/coenraadhuman/hyrule-progress/commit/c83d84514f5ecac2029341be694629c6589a0f81f810b5f097740c3554fd08e3))

## [1.17.3](https://github.com/coenraadhuman/hyrule-progress/compare/1.17.2...1.17.3) (2026-12-24)

### Bug Fixes

* drawing new map icons no longer leaves the app holding their memory ([de5faf1](https://github.com/coenraadhuman/hyrule-progress/commit/de5faf1bdc927f7fa64aa3d9b15107a41b7a2f1d1a20c8d77e1ce9c697e924fa))

### Performance Improvements

* the app no longer loads what only a build needs, so it stays smaller beside the game ([5724593](https://github.com/coenraadhuman/hyrule-progress/commit/5724593fc951479488df726733cc5ae57734c5f6da4a3606e93b063293e80263))

## [1.17.2](https://github.com/coenraadhuman/hyrule-progress/compare/1.17.1...1.17.2) (2026-12-24)

### Bug Fixes

* the app gives back the memory a rebuild used, so it stays small beside the game ([883bb5c](https://github.com/coenraadhuman/hyrule-progress/commit/883bb5c9ad9b3e652741695ee510a97b2fb3f9fabfd9abca1ff4a7f93fba6dfa))

## [1.17.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.17.0...1.17.1) (2026-12-24)

### Bug Fixes

* the button to the other game is always on its own line, under the game's name ([29289d0](https://github.com/coenraadhuman/hyrule-progress/commit/29289d01960df95460fd012ae3f66363c1ddca3adcbe91a8d8ba9afed2ecabd4))

## [1.17.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.16.6...1.17.0) (2026-12-24)

### Features

* dates and times follow your computer's own format, in both games ([2eaea5d](https://github.com/coenraadhuman/hyrule-progress/commit/2eaea5da8c3597a4fcaa16dba27398953bb8925126e7db6a5779917ff0ec2f74))
* Spoiler-Free settings on each tab, in both games, and the Outfits tab is now Armor ([7147d95](https://github.com/coenraadhuman/hyrule-progress/commit/7147d95725982744676acabb1e48218762394628d783b75692721ac5e1d940c2))

### Tests

* page tests no longer depend on the order the test files run in ([6fa6eb2](https://github.com/coenraadhuman/hyrule-progress/commit/6fa6eb29a06d9ff2ad74eaa75684daaa23cfa5fb4b9a3bdcf49c70fca97c6da6))
* the page's tests pass in any order, and the check runs them in a random one ([4266219](https://github.com/coenraadhuman/hyrule-progress/commit/42662193a9cfa944aa8a08e1e60c6bb3f3f6e7c7e29d0d4f5e558fcec62c225c))

## [1.16.6](https://github.com/coenraadhuman/hyrule-progress/compare/1.16.5...1.16.6) (2026-12-23)

### Bug Fixes

* names and labels are cased the same way throughout, as the game writes them ([afc7e76](https://github.com/coenraadhuman/hyrule-progress/commit/afc7e76d9c24055aa4066bf77c6f957bca206a3557dd87bc6d0f2f8767060c22))

## [1.16.5](https://github.com/coenraadhuman/hyrule-progress/compare/1.16.4...1.16.5) (2026-12-23)

### Bug Fixes

* phones and tablets show what the spoiler-free and map settings do ([ecfdbb8](https://github.com/coenraadhuman/hyrule-progress/commit/ecfdbb8612ed4a59920781358bfc30a72f4bb6f9beaceb4a9af0162cfa83f570))

## [1.16.4](https://github.com/coenraadhuman/hyrule-progress/compare/1.16.3...1.16.4) (2026-12-23)

### Bug Fixes

* popups open clear of the map's buttons, and no stray line beside Link ([e54e660](https://github.com/coenraadhuman/hyrule-progress/commit/e54e6603329768cdc724b2c9467d0b788e117754944aac5c306b0b7837dcc6a6))

## [1.16.3](https://github.com/coenraadhuman/hyrule-progress/compare/1.16.2...1.16.3) (2026-12-22)

### Bug Fixes

* the map opens filling the screen, not as a band on an upright phone ([377b1a3](https://github.com/coenraadhuman/hyrule-progress/commit/377b1a35100b8f59fd349a17d54a96d3ce19508e3aca838ff0f71bf342e95b5d))

## [1.16.2](https://github.com/coenraadhuman/hyrule-progress/compare/1.16.1...1.16.2) (2026-12-22)

### Bug Fixes

* Settings has no Save that only closes, and Try again tries again ([8be18a2](https://github.com/coenraadhuman/hyrule-progress/commit/8be18a25d527f08fbafd3664c20dfe4947e3bf3e77dc36457e892c43dbe9514e))

### Styles

* one look for the panel's tabs, buttons and close marks ([5b5a5e5](https://github.com/coenraadhuman/hyrule-progress/commit/5b5a5e5141970e083d2f022f9b2275f43840218e629c647bba266b1b41f6e529))

## [1.16.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.16.0...1.16.1) (2026-12-22)

### Bug Fixes

* finger-sized zoom buttons on tablets held sideways ([6414c20](https://github.com/coenraadhuman/hyrule-progress/commit/6414c20a5a1c4e385fbf16f26ec4251b44ff8bb77aaebc78053c909aaceb8175))

## [1.16.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.15.0...1.16.0) (2026-12-22)

### Features

* finger-sized buttons and tap wording on phones and tablet ([9f02fc5](https://github.com/coenraadhuman/hyrule-progress/commit/9f02fc540749b890408f69efa02021582667218a67c6db06324c3fb6377a4213))

## [1.15.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.14.0...1.15.0) (2026-12-22)

### Features

* hold a finger on the map to set a target or add a marker on a phone or tablet ([de952f0](https://github.com/coenraadhuman/hyrule-progress/commit/de952f0a6c7746b225b163ab383998ec05bc9e3f08e4d8531f9c6fba5e7e1bc1))

## [1.14.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.10...1.14.0) (2026-12-22)

### Features

* the panel slides over the map on phones and tablets, and hides on a PC ([b01e87e](https://github.com/coenraadhuman/hyrule-progress/commit/b01e87e561311266e573cea503f63f2f9588f8a3711a974b72c15e84855b685a))

## [1.13.10](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.9...1.13.10) (2026-12-22)

### Bug Fixes

* Settings closes with ×, Escape or a click outside it ([59b410d](https://github.com/coenraadhuman/hyrule-progress/commit/59b410d8d57fe3ca383fb10898b83147c8f2013e9d661ba268acba1a919ea36b))

## [1.13.9](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.8...1.13.9) (2026-12-22)

### Performance Improvements

* the map keeps moving while the uncovered areas are laid ([0c16de5](https://github.com/coenraadhuman/hyrule-progress/commit/0c16de5bf00ec6c3bfaa0d8be1dbc03701c4791d3e19b8d6f7ed7d9d7b257817))

## [1.13.8](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.7...1.13.8) (2026-12-22)

### Bug Fixes

* switching the map reveal off is remembered ([40f98b3](https://github.com/coenraadhuman/hyrule-progress/commit/40f98b33dd20555a1525fb88db3bcbbe6b6dd6b2d8dd4c70e0f46c37b0c608a4))

## [1.13.7](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.6...1.13.7) (2026-12-22)

### Performance Improvements

* the app starts about a third quicker and uses less memory ([c4d8fc6](https://github.com/coenraadhuman/hyrule-progress/commit/c4d8fc65a959030ef5034ff82e2f07491c5baf22ed042d039155176d2da72e92))

### Documentation

* readme features for to avoid spoilers ([8986aea](https://github.com/coenraadhuman/hyrule-progress/commit/8986aea735696002c0f286f7a354a440fcab2a05a56fcd75dbc321c56d30df1d))

## [1.13.6](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.5...1.13.6) (2026-12-22)

### Performance Improvements

* the closest map tiles are drawn about 40% faster at setup ([ff002d8](https://github.com/coenraadhuman/hyrule-progress/commit/ff002d8eb53a4616572d599b473f4ffb8c95a13e9f6a62192f11a192948e248a))

## [1.13.5](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.4...1.13.5) (2026-12-22)

### Performance Improvements

* Breath of the Wild's setup reads its game files much faster ([efa5e6d](https://github.com/coenraadhuman/hyrule-progress/commit/efa5e6db1f90a763ebbc0eca09295cbb3dbec3125b829c720857549ec2413aaa))

## [1.13.4](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.3...1.13.4) (2026-12-22)

### Performance Improvements

* Tears of the Kingdom's closest map tiles are drawn 14% faster ([3367b3a](https://github.com/coenraadhuman/hyrule-progress/commit/3367b3ad0a53f64a4f63295b2d0bb13aaccd01167d3d1bf00eccaaf0f337a1cd))
* Tears of the Kingdom's setup finds what each tower uncovers twice as fast ([a2c28e0](https://github.com/coenraadhuman/hyrule-progress/commit/a2c28e021cd1c8f3ede981199a6f947b6d8dcfa728ec781fe6d87d135925bfee))

## [1.13.3](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.2...1.13.3) (2026-12-22)

### Performance Improvements

* the page opens a little quicker with the outfits' prices ([95c9c4b](https://github.com/coenraadhuman/hyrule-progress/commit/95c9c4b686874691ab6c95ce96f123acb1cc674ffe683e7b42d6d5cf43634a1f))

## [1.13.2](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.1...1.13.2) (2026-12-22)

### Performance Improvements

* the map opens without a long freeze while it lays your towers' masks ([f5a1e01](https://github.com/coenraadhuman/hyrule-progress/commit/f5a1e013181dc9e93c6bad87100ab49a03afac47c4843b70a28333cce8b1da25))

## [1.13.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.13.0...1.13.1) (2026-12-22)

### Performance Improvements

* the map no longer stalls each time your save changes ([39549cc](https://github.com/coenraadhuman/hyrule-progress/commit/39549cc2b5e9ea55ff090f4fba25ec582c7426be5f78c4353cb97d262fd86e18))

## [1.13.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.12.2...1.13.0) (2026-12-22)

### Features

* places your towers haven't uncovered stay off the map ([5d9122e](https://github.com/coenraadhuman/hyrule-progress/commit/5d9122e325a7a319f055e02554c0ebe608496a7cc9c60ae2642b00fd6ceead9b))
* the map shows only what your towers have uncovered ([b426707](https://github.com/coenraadhuman/hyrule-progress/commit/b4267076db13ab1f2b66f180399eb9b070f5e64efb31caae976a2f7564d6de0f))

### Code Refactoring

* server.py only starts the app, and the app keeps a proper log ([b5792a0](https://github.com/coenraadhuman/hyrule-progress/commit/b5792a096e5db43417c7c50c738e6ddae217b6f85aa5e6609e243fd4af4b1d3f))
* the app window and mini map in modules of their own ([86ff714](https://github.com/coenraadhuman/hyrule-progress/commit/86ff71445713dbf57c29837acd8c99eb109e5df77a11ec550a508e2c1649f4f8))
* the page build and the phone view say what they do in the log ([8b53105](https://github.com/coenraadhuman/hyrule-progress/commit/8b5310590436293b9fe6c364a3925e641ce31d16f727b46ad4dc3109e4e966f8))

### Tests

* the tests hold on Windows too ([f87031c](https://github.com/coenraadhuman/hyrule-progress/commit/f87031cf4e8264039f3888aaf0288758c7443a1000045b13c7aa30a8e998a135))

### Miscellaneous Chores

* Breath of the Wild's setup also draws the blueprint map and what each tower uncovers ([8cc55eb](https://github.com/coenraadhuman/hyrule-progress/commit/8cc55ebfe8e2390ee612843dc71ad7f22bfa5a1b793d7b99dad057526a2198f9))
* Tears of the Kingdom's setup also draws the blueprint map and what each tower uncovers ([766d09e](https://github.com/coenraadhuman/hyrule-progress/commit/766d09e5d3c9020b3194475ec1f2084e5fcfd44fb24ef28f7336009c253ca305))

## [1.12.2](https://github.com/coenraadhuman/hyrule-progress/compare/1.12.1...1.12.2) (2026-12-21)

### Bug Fixes

* Play starts Savage Wind's AppImage on Linux ([00cfb5f](https://github.com/coenraadhuman/hyrule-progress/commit/00cfb5f33cfb8e4bd18c3fe91c847bf482e009261748f3a59f5a112eca741198))

### Code Refactoring

* the check for a newer release in a module of its own ([d942d30](https://github.com/coenraadhuman/hyrule-progress/commit/d942d3082b90e22a1ebb320c5674ee033e03caf7994cb1487ee263f9ddfdb1f1))
* the folder and file windows in a module of their own ([8a3d273](https://github.com/coenraadhuman/hyrule-progress/commit/8a3d273f076c56735fad0be7fcb3e979c8841eec294b9e03d5aa81debee534c7))
* the live position and teleport belong to Breath of the Wild ([321cc2a](https://github.com/coenraadhuman/hyrule-progress/commit/321cc2aaa21255f88fc7ef50f0d050222897475663e4b2f8478e2f44e0704a4f))
* the phone view's listener in a module of its own ([e93967c](https://github.com/coenraadhuman/hyrule-progress/commit/e93967c63c499c70c67c685c11b2d2829a384c0a772be495b7f2f4ce11e77734))

## [1.12.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.12.0...1.12.1) (2026-12-21)

### Bug Fixes

* a Windows that won't say its display language is logged instead of hidden ([d791119](https://github.com/coenraadhuman/hyrule-progress/commit/d7911190fbf08024aac0a8a8a2f94acc1d4259891bab56627af41258c77eb4e5))

### Documentation

* install and update the AppImage with Gear Lever ([bfbb983](https://github.com/coenraadhuman/hyrule-progress/commit/bfbb983463caee9221ca77046bff3c05c789e75305d79a21d82399dae5acf121))

### Code Refactoring

* Breath of the Wild reads its places from the location markers in a module of their own ([66e71fe](https://github.com/coenraadhuman/hyrule-progress/commit/66e71fe9a9c06ea5823ba5c0b924da6d96b2a2bf9396ac2b45d072b1d1b8d550))
* Breath of the Wild reads parameter files in small steps ([e6d9ef1](https://github.com/coenraadhuman/hyrule-progress/commit/e6d9ef1d903197f97e56b05428a99dc06f6bb91d89f9045591cccb48ddda2758))
* Breath of the Wild reads what its placed actors give the map in a module of their own ([5679188](https://github.com/coenraadhuman/hyrule-progress/commit/567918869da15d42bacfd3c4106360317f59fe5941cbac243aa0dbe3b8625d02))
* Breath of the Wild's map build in small modules, as Tears of the Kingdom's ([2705454](https://github.com/coenraadhuman/hyrule-progress/commit/27054543681e65c03a60b376d54561e74f6f983c487bd78afa6d8abc702a5ed9))

## [1.12.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.11.0...1.12.0) (2026-12-21)

### Features

* Breath of the Wild's DLC quests and armor marked DLC, and left out without the DLC ([3be1018](https://github.com/coenraadhuman/hyrule-progress/commit/3be1018710456891ed947843b9f2a7dd36db52633f295f64639fb53884d6b312))

## [1.11.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.10.0...1.11.0) (2026-12-21)

### Features

* the map finds Breath of the Wild's DLC and marks what it adds ([86a5819](https://github.com/coenraadhuman/hyrule-progress/commit/86a5819b47f52f5ccae6d5d8be3efcb4ad132c132e42117ac01c63de61f5b6f8))

## [1.10.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.12...1.10.0) (2026-12-21)

### Features

* import and export markers and settings with BotW and TotK Progress Map ([d4af3ba](https://github.com/coenraadhuman/hyrule-progress/commit/d4af3baf5a9573a375aa9e178f605c83ba097216b413a7ba5c15fe1e75f15a18))

## [1.9.12](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.11...1.9.12) (2026-12-21)

### Bug Fixes

* going back to BotW Progress Map keeps its settings and markers ([ab16082](https://github.com/coenraadhuman/hyrule-progress/commit/ab16082015843e6116d51d5eeac2b71fa4c1e830f53178fb83e0bd7e0e519a40))

### Code Refactoring

* both games find where a quest starts through one shared module ([1ca0154](https://github.com/coenraadhuman/hyrule-progress/commit/1ca015407ec3ae0dcb22cddf42dd16c3ee578e676ec20dae6c57656db43c3af1))
* both games find where to get each outfit piece through one shared module ([e862d36](https://github.com/coenraadhuman/hyrule-progress/commit/e862d368f78ff29218089d4cb02b18ee6defead3079110592fdbe23168870ef6))
* both games write the outfit pictures through one shared module ([04885a5](https://github.com/coenraadhuman/hyrule-progress/commit/04885a5b2b57b4eee8f0d3701515c00450d78761d292a59becb3aeb0cb939f50))
* Breath of the Wild builds its outfits and quests the way Tears of the Kingdom does ([640a1f3](https://github.com/coenraadhuman/hyrule-progress/commit/640a1f3cf0f505c4a54f6901b85a49f45440339360ab07ac86b1bff9cb35385f))
* Breath of the Wild reads its map sections in a module of their own ([e1ed1b3](https://github.com/coenraadhuman/hyrule-progress/commit/e1ed1b3f2c1d74ea828f2347c0d6cbf72a8a23e9872633632fd68f1e4833d03f))

## [1.9.11](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.10...1.9.11) (2026-12-20)

### Performance Improvements

* Tears of the Kingdom's saves are read in half the time ([82eb7f6](https://github.com/coenraadhuman/hyrule-progress/commit/82eb7f6c5b751b7fca76387ad4815ddcb9f7185c85c5aeab90d5dd8bdfe8ea73))

### Documentation

* benchmarks of a Nuitka build, and why the app stays on PyInstaller ([bb59bc6](https://github.com/coenraadhuman/hyrule-progress/commit/bb59bc61c79f2f4566459b6f7d15ed143c457820c83d2854e46be58729d45786))

## [1.9.10](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.9...1.9.10) (2026-12-19)

### Bug Fixes

* Tears of the Kingdom's schema stones sit where the game hands them out ([82edb9d](https://github.com/coenraadhuman/hyrule-progress/commit/82edb9d98227cdf49c75f125acf5d7c325f0213be5891ebbfa44c9683b4772fb))

## [1.9.9](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.8...1.9.9) (2026-12-19)

### Bug Fixes

* Breath of the Wild quest rewards and gifts come from the game's own event flows ([43785de](https://github.com/coenraadhuman/hyrule-progress/commit/43785ded36c2c63e1b752ef13c1e91f9683f4a589606493f25040c84c9a594b3))

## [1.9.8](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.7...1.9.8) (2026-12-19)

### Bug Fixes

* Breath of the Wild amiibo rewards come from the game's own drop tables ([bd6fbef](https://github.com/coenraadhuman/hyrule-progress/commit/bd6fbef7acf598e4ad68a7459ed2a5a4fc34de0dc17c8d9577e8828620080170))

## [1.9.7](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.6...1.9.7) (2026-12-19)

### Bug Fixes

* armor set names follow your game's language ([8198af2](https://github.com/coenraadhuman/hyrule-progress/commit/8198af27f4de3c4f2fe50ab888626297527e537a3e878f77c21f962bddacdb49))

## [1.9.6](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.5...1.9.6) (2026-12-19)

### Bug Fixes

* armor effects show in your game's own words and language ([7f9696e](https://github.com/coenraadhuman/hyrule-progress/commit/7f9696e4b23c4d8c54b74ef9ee6111e469b18ec7d3a8e66dd9ac7ff9fce62a04))

### Documentation

* note the one Tears of the Kingdom save value the game files don't name ([b79c1bd](https://github.com/coenraadhuman/hyrule-progress/commit/b79c1bdebe4fb350425a17be35ac35e6f2dff49f86a15803c6b2a7d4e33c97fd))

## [1.9.5](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.4...1.9.5) (2026-12-19)

### Bug Fixes

* Tears of the Kingdom saves are read by their own header, not a built-in hash ([559384d](https://github.com/coenraadhuman/hyrule-progress/commit/559384d76c285a9ddaea6b871016157c9af784df5d15076f3a7113a71dcb17e5))

## [1.9.4](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.3...1.9.4) (2026-12-19)

### Bug Fixes

* map and outfit totals count what your game files hold ([f3a6f3a](https://github.com/coenraadhuman/hyrule-progress/commit/f3a6f3a28629ee365597f077586593bb0b98ed4ba65462eb0ade2ee8c0232221))

### Code Refactoring

* move Breath of the Wild's own map icons into its game folder ([468acba](https://github.com/coenraadhuman/hyrule-progress/commit/468acba430c1284859b3f86f5ef6c917f71453d3a67385d98892e2d663e188a4))
* move Breath of the Wild's own map icons into its game folder ([8da23ac](https://github.com/coenraadhuman/hyrule-progress/commit/8da23ac9982eff5ddbc2a3a4ac0358c7a2b59104e50d2ee9a92ddd3db9305478))

## [1.9.3](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.2...1.9.3) (2026-12-18)

### Performance Improvements

* Tears of the Kingdom draws its map about 4 times faster at setup ([a9ff971](https://github.com/coenraadhuman/hyrule-progress/commit/a9ff971d5a5e8f3f2070a63e50fb594f2b75416b3bc09272e351d4b3212a24bd))

## [1.9.2](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.1...1.9.2) (2026-12-18)

### Performance Improvements

* Breath of the Wild sets up about 30 seconds faster, reading each game file once per build ([d11bb79](https://github.com/coenraadhuman/hyrule-progress/commit/d11bb7979e2a9403533d28167d323acefc239f462cd5f7ae7b9b90bf3f9ef120))

## [1.9.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.9.0...1.9.1) (2026-12-18)

### Bug Fixes

* missing copyright for phatnguyen-v1 on the licence ([d0df2c3](https://github.com/coenraadhuman/hyrule-progress/commit/d0df2c30e2abb8ffe79c72aa82cb378ab985c6b41dc5a6c17f3655dcf74420d8))

### Code Refactoring

* one shared install check for both games, each game only describing its folders ([91bb386](https://github.com/coenraadhuman/hyrule-progress/commit/91bb386e72875a9cf988db11e4274867909805c8a9bfc508cda10c18deb22c2b))

## [1.9.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.8.0...1.9.0) (2026-12-18)

### Features

* quests that aren't available yet say which quest unlocks them, and Tears of the Kingdom armor shows its set bonus ([95f3146](https://github.com/coenraadhuman/hyrule-progress/commit/95f3146b5d4c5fca63ce94ba2493825013b199f4e30430df9e91d3c77046a64d))

### Bug Fixes

* switching to the other game updates its map data after an app update ([96af4e1](https://github.com/coenraadhuman/hyrule-progress/commit/96af4e12d21989b0e77419e22e6a4a2260faf14e4c7ef6255846a1204514528b))

## [1.8.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.7.0...1.8.0) (2026-12-18)

### Features

* Tears of the Kingdom's dragons and the routes they fly ([ee1b2a6](https://github.com/coenraadhuman/hyrule-progress/commit/ee1b2a6a0e41066519f1ee8f24007ab73fdac4f2dee7e1de81bb96e533f7944c))

## [1.7.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.6.0...1.7.0) (2026-12-18)

### Features

* Tears of the Kingdom's chest popups say how the chest is hidden ([b0834bb](https://github.com/coenraadhuman/hyrule-progress/commit/b0834bb3338061615234555af8c949d87921f525554d14e7d149b0bcd9a42e97))

## [1.6.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.5.0...1.6.0) (2026-12-17)

### Features

* Tears of the Kingdom's boss popups name the boss, its title and a Hinox's necklace ([c51fc63](https://github.com/coenraadhuman/hyrule-progress/commit/c51fc63eaf4de92beb1aa5fa3dd0eb241f1b1717e3bd9c6749357f7a55381d1b))

## [1.5.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.4.2...1.5.0) (2026-12-17)

### Features

* Stables, Tech Labs, Malanya, Goddess Statues and cooking pots in Tears of the Kingdom ([c4e2490](https://github.com/coenraadhuman/hyrule-progress/commit/c4e24907487f1849ef8142eecdeadc7ed189f5d976fc17a5983490f260394130))

### Continuous Integration

* release the Linux AppImage as supported and pause the macOS build ([d53addf](https://github.com/coenraadhuman/hyrule-progress/commit/d53addfaa6596833f50125dc3f2635830199c811d8d99577873b8b8d835479c8))

## [1.4.2](https://github.com/coenraadhuman/hyrule-progress/compare/1.4.1...1.4.2) (2026-12-17)

### Bug Fixes

* BotW setup no longer stops on a map actor without a place or a shop off the map ([27aa46e](https://github.com/coenraadhuman/hyrule-progress/commit/27aa46ea86ae4c2a3a1534718a411a695dd7518de80b7892e6f304c7ae93778b))

### Code Refactoring

* move the map position helpers into core ([d5355cc](https://github.com/coenraadhuman/hyrule-progress/commit/d5355cc16727d25c1573e7808da5edfe07878cb20382887f701d06e46226bf11))
* one set of map position, JSON and quest text helpers for both games ([8d2dc10](https://github.com/coenraadhuman/hyrule-progress/commit/8d2dc100133e7b9fca56c55704da93eb77b0e20752e08d49336153ea7fa0e604))

### Tests

* pin what the BotW map, quest and outfit builds make ([cb8d7a7](https://github.com/coenraadhuman/hyrule-progress/commit/cb8d7a7428b150974f266419a08160f575b5227efeb84e1bd3ac7ac66022b8ab))

## [1.4.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.4.0...1.4.1) (2026-12-17)

### Bug Fixes

* full app through a tunnel or reverse proxy; phone view only on the network listener ([f2cff71](https://github.com/coenraadhuman/hyrule-progress/commit/f2cff712521a44f83dd15cbd9bbe21afc24b0e0dcff0cff4c8dc47aa5ae37040))

## [1.4.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.3.0...1.4.0) (2026-12-17)

### Features

* your phone can show the other game, without changing what the PC shows ([7887568](https://github.com/coenraadhuman/hyrule-progress/commit/78875685383fdf635feb86315aa648b1eef4f6cc56ccf89181e4e9d46731ba67))

### Documentation

* a page per feature, linked from the README's feature list ([520a960](https://github.com/coenraadhuman/hyrule-progress/commit/520a96063c3c68b2cc9d89113ca88b09cc89478350c680d51d91efdf2dac960c))
* move the feature docs into docs/features/ ([ae283e0](https://github.com/coenraadhuman/hyrule-progress/commit/ae283e046bcceb13b9f06751d5647632294b48ca1d810a7f55cca7c5594e369a))

### Miscellaneous Chores

* docs ([9d6796b](https://github.com/coenraadhuman/hyrule-progress/commit/9d6796b4b20922ff9e93ad3a624b7934a4ecfc42b40651909d4cbb51f5c52a02))

## [1.3.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.2.0...1.3.0) (2026-12-16)

### Features

* the app's own words in every language the games have ([c46d022](https://github.com/coenraadhuman/hyrule-progress/commit/c46d022464796f10bb3baa947ea28a6ed1a6919e38a22e57a38307ea55eb60a7))

## [1.2.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.1.0...1.2.0) (2026-12-16)

### Features

* the panel says which game is shown, with a button to switch to the other ([5cf9883](https://github.com/coenraadhuman/hyrule-progress/commit/5cf9883a8d4a8b505d12b9e89d94900108bf12d45fb3eb5d2cf1acc0fc11120e))

### Bug Fixes

* the save picker looks like the rest of the panel ([8265b73](https://github.com/coenraadhuman/hyrule-progress/commit/8265b731ab823a2fdad7c2e9ddd6a58177bd1e49be8f1184d117cfb3c44352ca))

## [1.1.0](https://github.com/coenraadhuman/hyrule-progress/compare/1.0.3...1.1.0) (2026-12-16)

### Features

* the search suggests places as you type and shows the one you pick on the map ([e6dc559](https://github.com/coenraadhuman/hyrule-progress/commit/e6dc5595af37fa12f30fdd150d3dcc2b334fbeb95c5046a066d2e4d035a15b58))

## [1.0.3](https://github.com/coenraadhuman/hyrule-progress/compare/1.0.2...1.0.3) (2026-12-16)

### Bug Fixes

* zooming all the way in no longer turns the map black ([ca570df](https://github.com/coenraadhuman/hyrule-progress/commit/ca570dfa9824ea0341d3f55af1a772aed580a032875e80e506719ada78a926f0))

### Code Refactoring

* move the page into src/web ([8771a0e](https://github.com/coenraadhuman/hyrule-progress/commit/8771a0ee00aea40dd4a9936237f5078627623eae5be972f282c0933367d3dc93))
* move the Python into src/python and its tests into tests/python ([38c0ec7](https://github.com/coenraadhuman/hyrule-progress/commit/38c0ec7d323f26520b2e4ae0f64b4084cf354512f6495c6a3a2db9663d5533ff))
* rename the games' parts of the page to TypeScript ([0d5854b](https://github.com/coenraadhuman/hyrule-progress/commit/0d5854b573851676b2f11a670f73ada2e69c24e13be45f513a02024b3b8252ab))
* rename the games' parts of the page to TypeScript ([df72876](https://github.com/coenraadhuman/hyrule-progress/commit/df728766ed305b7fba3d1d39caed8fa16e6ee2f5ef4da311f2ba39e9ff28c184))

### Tests

* benchmark the map's frame rate on the graphics card, against the originals ([dd69186](https://github.com/coenraadhuman/hyrule-progress/commit/dd69186c021698a9e74f11157271b54e1638541bda0a3710cf5979fa31a6fc95))

### Build System

* habit-hooks checks the page's TypeScript, and the page is reshaped to pass ([a29a01d](https://github.com/coenraadhuman/hyrule-progress/commit/a29a01dfa6358b09f7868d96d992322a09b00414bf7f34b32fd0b00539af54a0))

## [1.0.2](https://github.com/coenraadhuman/hyrule-progress/compare/1.0.1...1.0.2) (2026-12-16)

### Performance Improvements

* the map pans and zooms smoothly with every marker shown ([7b454ee](https://github.com/coenraadhuman/hyrule-progress/commit/7b454eea89a1d37a05de0e1601fa435486e61aaf50c1996b35886285139b1bfc))

## [1.0.1](https://github.com/coenraadhuman/hyrule-progress/compare/1.0.0...1.0.1) (2026-12-16)

### Performance Improvements

* switch over to sockets instead of polling ([11aea22](https://github.com/coenraadhuman/hyrule-progress/commit/11aea22df5a88bce34359dc063256e9edd75a15e51d8f2b8bfe722aea17daa1c))

### Documentation

* clean up benchmarks ([71c8eb0](https://github.com/coenraadhuman/hyrule-progress/commit/71c8eb0e811e31dd3700c5b3509d85943a5e635bcd082abffe416e810947ee63))

## 1.0.0 (2026-12-16)

### Performance Improvements

* the map serves at once, also while you pan and zoom ([98ad635](https://github.com/coenraadhuman/hyrule-progress/commit/98ad63506dc2733db20f2b24114a1d532cc2c4f9a40af0995e7edf7317db78f7))

### Documentation

* benchmarks against the apps it was made from ([9354c05](https://github.com/coenraadhuman/hyrule-progress/commit/9354c0515137741ac448a19983ca9d075559e97dd8139350ae85ad8cc08d40e2))
* readme ([236afe6](https://github.com/coenraadhuman/hyrule-progress/commit/236afe6ab79a5ea05a60b887770236e0650d2afd2de4bd3aa84fc7c2afe3fafa))

### Code Refactoring

* move tears of the kingdom into the same codebase ([b7be992](https://github.com/coenraadhuman/hyrule-progress/commit/b7be992e649c51fac5e85b94db765a17b7bbddecc4da5b7d0deab6381419d898))
* move the code from botw-progressinto core/ and games/botw/ under hyrule-progress ([3d6c91e](https://github.com/coenraadhuman/hyrule-progress/commit/3d6c91eb3e82d3bdbec233015f96c28e99903077fafefc618285df75e1b47842))
* reach each game through one game interface ([eba1cd2](https://github.com/coenraadhuman/hyrule-progress/commit/eba1cd25fc4df2cd0113b7f1b25de3628d1f0b34a1325b15900d8d69116edf42))
* tears of the kingdom in small, tested parts, checked on a real install ([57e09dc](https://github.com/coenraadhuman/hyrule-progress/commit/57e09dc096bbff62ac94ff886273c38cdfc523de474d370836e4f64709609306))
