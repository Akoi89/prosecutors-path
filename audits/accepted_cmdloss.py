# Rows of jpn/spt.bin whose commands differ from the fan's, read and accepted for audit_cmdloss.py.
# (entry, string): (fingerprint of both command lists, reason letters). A further change to an
# accepted row changes its fingerprint and is reported; so is a listed row that no longer differs.
#
# The letters must cover every code that is added or taken out in the row (audit_cmdloss.py checks
# this): P, C and F cover the codes in LETTER_CODES, N the codes named in the row's own NOTES entry,
# R covers none.
#
# Rows where a walk or move position differs (E111, E133, E13C, E13D, E13F, E140, E142 arguments) are
# audit_indexargs.py's: it compares those values with the fan's.

REASONS = {
    'P': 'pose, wait, sound, flash, shake, animation or turn commands follow Capcom\'s timing for the official line',
    'R': 'the same commands with the same arguments, in another place in the string',
    'C': 'a text colour span follows the official wording',
    'F': 'adds a fade, as the official script has it there',
    'N': 'the row\'s own reason, under NOTES',
}

LETTER_CODES = {
    'P': (0xE112, 0xE122, 0xE123, 0xE125, 0xE12F, 0xE13E, 0xE152, 0xE156, 0xE188, 0xE1D1,
          0xE1D2, 0xE1D5, 0xE1D9, 0xE1DA, 0xE280, 0xE281, 0xE282, 0xE283, 0xE284, 0xE285,),
    'C': (0xE040, 0xE041, 0xE042, 0xE043, 0xE04C, 0xE04D,),
    'F': (0xE10D, 0xE10E,),
    'R': (),
    'N': (),
}

# (entry, string): (the codes this reason is about, the reason)
NOTES = {
    (4, 4): ((0xE041,),
        'one more {E041} (orange on) in front of the location card, which turns it on anyway: the save pad, SAVE_PADS in tools/inject.py'),
    (9, 26): ((0xE100, 0xE176,),
        "the fan's own stop-music {E176 2 0} is in neither Capcom's script nor the Japanese; {E100} as often as in the Japanese"),
    (15, 21): ((0xE100,),
        "{E100} (message window on/off) one time more than the fan has in this string, where Capcom's text breaks differently"),
    (24, 1): ((0xE100,),
        "{E100} (message window on/off) one time more than the fan has in this string, where Capcom's text breaks differently"),
    (27, 1): ((0xE100,),
        '{E100} (message window on/off) one time fewer than the fan; the next string has one more, the two together carry the same'),
    (27, 2): ((0xE100,),
        "{E100} (message window on/off) one time more than the fan has in this string, where Capcom's text breaks differently"),
    (80, 31): ((0xE100,),
        '{E100} (message window on/off) one time fewer than the fan; the next string has one more, the two together carry the same'),
    (80, 32): ((0xE100,),
        "{E100} (message window on/off) one time more than the fan has in this string, where Capcom's text breaks differently"),
    (96, 5): ((0xE100, 0xE1C0,),
        'one more {E1C0 1}/{E1C0 0} pair with its {E100}s than the fan and the Japanese; on and off still alternate and end off'),
    (99, 5): ((0xE155, 0xE15A,),
        'one more {E155 45 3 3}, the command the fan gives actors 0, 1, 2, 10 and 11 here, with its {E15A} on/off'),
    (100, 25): ((0xE17D,),
        'two {E17D} (talk option reset) the fan added are gone; the 1.11.6 script review saw no talk row hidden or shown differently'),
    (111, 0): ((0xE17A,),
        '{E17A 0 4 0}, which the Japanese has and the fan dropped; {E17A} now equals the Japanese'),
    (111, 19): ((0xE174,),
        '{E174 0 0}, which the Japanese has and the fan dropped; {E174} now equals the Japanese'),
    (115, 0): ((0xE1CB,),
        '{E1CB 47 0 0}, which the Japanese has and the fan dropped; {E1CB} now equals the Japanese'),
    (116, 1): ((0xE22A,),
        '{E22A}, which the Japanese has and the fan dropped'),
    (156, 0): ((0xE115,),
        "adds {E115 33} and {E115 46}; neither actor is commanded again in the entry's later strings"),
    (171, 0): ((0xE1B8,),
        'adds {E1B8 12 0}, which hides actor 12; he is not commanded again in the entry'),
    (186, 3): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the choice; neither the fan nor the Japanese have it'),
    (186, 4): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the choice; neither the fan nor the Japanese have it'),
    (186, 5): ((0xE12C,),
        'adds {E12C 0 6}, clearing a flag that is already clear'),
    (186, 6): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the choice; neither the fan nor the Japanese have it'),
    (186, 8): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the choice; neither the fan nor the Japanese have it'),
    (210, 1): ((0xE211,),
        'the {E211} pair (flag bit 6, which no code reads) is gone'),
    (214, 0): ((0xE211,),
        'the {E211} pair (flag bit 6, which no code reads) is gone'),
    (218, 0): ((0xE211,),
        'the {E211} pair (flag bit 6, which no code reads) is gone'),
    (219, 0): ((0xE12B, 0xE143,),
        'adds {E12B}{E143} before the scene set-up; the fan and the Japanese have neither here (the pair stands together in 5 other fan strings). Read from the code: {E12B} makes the camera follow nobody, {E143} waits until a camera move has ended (0x20DF72C). Inferred: the player sees nothing, as this runs under black in a scene of portraits with no camera command'),
    (221, 0): ((0xE211,),
        'the {E211} pair (flag bit 6, which no code reads) is gone'),
    (234, 5): ((0xE1C3, 0xE100,),
        '{E1C3} and its {E100} moved across the border to the next string; the two strings together carry the same'),
    (234, 6): ((0xE1C3, 0xE100,),
        '{E1C3} and its {E100} moved across the border from the string before; the two strings together carry the same'),
    (239, 0): ((0xE1A8,),
        'adds {E1A8} (draw order of actors 0 and 45) in a cut that happens under black'),
    (239, 89): ((0xE100, 0xE1D0,),
        "{E1D0 6 5} is the fan's own, the Japanese has none; {E100} as often as in the Japanese"),
    (245, 3): ((0xE1C3, 0xE100,),
        '{E1C3} and its {E100} moved across the border to the next string; the two strings together carry the same'),
    (245, 4): ((0xE1C3, 0xE100,),
        '{E1C3} and its {E100} moved across the border from the string before; the two strings together carry the same'),
    (249, 1): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the menu; every way out sets it back'),
    (249, 2): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the menu; every way out sets it back'),
    (249, 3): ((0xE20E, 0xE19A,),
        "adds {E20E 1} (no-skip flag around the menu); the fan's second {E19A} is gone, the Japanese has one"),
    (249, 4): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the menu; every way out sets it back'),
    (249, 11): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the menu; every way out sets it back'),
    (249, 12): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the menu; every way out sets it back'),
    (249, 13): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the menu; every way out sets it back'),
    (249, 14): ((0xE20E,),
        'adds {E20E 0}/{E20E 1}, the no-skip flag around the menu; every way out sets it back'),
    (251, 0): ((0xE257,),
        'adds {E257 39 0}; actor 39 is not commanded again in the entry'),
    (251, 1): ((0xE1EA, 0xE100,),
        'an {E1EA} and its {E100} moved across the border between strings 1 and 2; together the two carry the same'),
    (251, 2): ((0xE1EA, 0xE100,),
        'an {E1EA} and its {E100} moved across the border between strings 1 and 2; together the two carry the same'),
    (258, 3): ((0xE100,),
        '{E100} (message window on/off) {E100 0} as well as {E100 1}, as in the Japanese'),
    (259, 75): ((0xE158,),
        'the evidence command {E158 188} moved from string 75 to string 80'),
    (259, 80): ((0xE158,),
        'the evidence command {E158 188} moved from string 75 to string 80'),
    (276, 3): ((0xE115,),
        'adds {E115 45}, which takes the bailiff away after his walk; inject.py lengthens the wait before it (WAIT_FIXES, issue 6) so he is off the screen by then'),
    (290, 0): ((0xE211,),
        'the {E211} pair (flag bit 6, which no code reads) is gone'),
    (307, 4): ((0xE1C3, 0xE100,),
        '{E1C3} and its {E100} moved across the border to the next string; the two strings together carry the same'),
    (307, 5): ((0xE1C3, 0xE100,),
        '{E1C3} and its {E100} moved across the border from the string before; the two strings together carry the same'),
    (310, 26): ((0xE12E,),
        'the jump is 0x1B as in the Japanese; the fan has 0x29'),
    (314, 2): ((0xE1B8,),
        'also hides actors 4, 1 and 14 ({E1B8 n 0}), which neither the fan nor the Japanese do; none of the three is commanded again in the entry'),
    (324, 4): ((0xE211,),
        'the {E211} pair (flag bit 6, which no code reads) is gone'),
    (326, 28): ((0xE1C3, 0xE100,),
        '{E1C3} and its {E100} moved across the border to the next string; the two strings together carry the same'),
    (326, 29): ((0xE1C3, 0xE100,),
        '{E1C3} and its {E100} moved across the border from the string before; the two strings together carry the same'),
    (330, 0): ((0xE142,),
        'adds {E142}, a camera pan to where the camera already is'),
    (331, 0): ((0xE1AC,),
        'adds {E1AC 1}: the lower screen panel goes off a little earlier'),
    (335, 68): ((0xE158,),
        'adds {E158 308} (evidence), in neither the fan nor the Japanese; read in the 1.11.6 script review'),
    (356, 2): ((0xE1B8, 0xE137,),
        '{E137} as often as in the Japanese; adds {E1B8 2 0}/{E1B8 2 1}, which hide and show actor 2'),
    (418, 3): ((0xE257,),
        'adds {E257 39 0}, in neither the fan nor the Japanese; actor 39 is animated right after and commanded again later. Read from the code: {E257} sets bit 7 of actor+0x22C, read only at 0x20BC772, in the small object that follows each actor. Inferred: that object is the ground shadow, so actor 39 loses it and nothing else changes (the fan has {E257 39 0} in 241/0)'),
    (418, 6): ((0xE257,),
        'adds {E257 39 0}, in neither the fan nor the Japanese; actor 39 is animated right after and commanded again later. Read from the code: {E257} sets bit 7 of actor+0x22C, read only at 0x20BC772, in the small object that follows each actor. Inferred: that object is the ground shadow, so actor 39 loses it and nothing else changes (the fan has {E257 39 0} in 241/0)'),
    (434, 0): ((0xE211,),
        'the single {E211 0} (flag bit 6, which no code reads) is gone'),
}

# (entry, string): (E104 ours, fan, E20D ours, fan). Line layout codes follow the official wording; a
# count other than the fan's is accepted only as listed here.
LAYOUT = {
    (11, 51): (0, 0, 4, 0),
    (21, 0): (0, 0, 2, 3),
    (21, 1): (0, 0, 1, 2),
    (23, 0): (0, 0, 2, 3),
    (27, 2): (9, 6, 0, 0),
    (32, 0): (6, 6, 0, 1),
    (52, 0): (3, 2, 0, 0),
    (74, 39): (4, 3, 0, 0),
    (80, 0): (0, 0, 2, 1),
    (80, 1): (0, 0, 2, 1),
    (92, 1): (0, 0, 4, 2),
    (98, 0): (0, 0, 4, 2),
    (152, 8): (0, 1, 0, 0),
    (154, 6): (2, 1, 0, 0),
    (167, 0): (0, 0, 2, 1),
    (167, 2): (0, 0, 2, 1),
    (168, 0): (0, 0, 2, 1),
    (168, 2): (0, 0, 2, 1),
    (199, 1): (0, 0, 0, 1),
    (199, 3): (0, 0, 0, 1),
    (201, 1): (8, 6, 0, 0),
    (206, 8): (1, 1, 2, 1),
    (241, 1): (2, 1, 0, 0),
    (242, 0): (0, 0, 4, 2),
    (248, 1): (0, 0, 4, 2),
    (249, 8): (7, 4, 0, 0),
    (252, 0): (0, 0, 4, 2),
    (254, 2): (5, 3, 0, 0),
    (258, 2): (2, 1, 0, 0),
    (258, 6): (2, 1, 0, 0),
    (302, 0): (0, 0, 2, 1),
    (302, 1): (0, 0, 2, 1),
    (305, 0): (0, 0, 4, 5),
    (309, 11): (2, 1, 0, 0),
    (312, 0): (0, 0, 5, 4),
    (312, 1): (0, 0, 2, 1),
    (324, 0): (0, 0, 2, 1),
    (324, 1): (0, 0, 2, 1),
    (326, 0): (0, 0, 2, 1),
    (326, 1): (0, 0, 2, 1),
    (332, 4): (10, 9, 0, 0),
    (332, 7): (9, 8, 0, 0),
    (332, 10): (10, 8, 0, 0),
    (334, 1): (11, 10, 0, 0),
}

_ROWS = """
4.1:0bea213d31f3:C 4.4:c3a5990a1b75:PN 5.3:8bfb91f2ffb1:C 6.2:65c4786d0294:C 6.3:ebed9c52fb83:C
6.4:3ad3de47ffd8:P 6.5:f1f2eb3ef7d6:R 6.6:3ab037d04ab6:R 6.22:11ea07dd3cb7:R 6.26:cfb31f627052:R
6.28:44bab657ea4a:R 6.29:88cb2b2bbf62:P 7.0:99e56131cdeb:C 7.2:11d2c5c37559:C 7.12:d69761d6f041:PC
7.17:5f48a0ba2d9f:C 7.23:cfb31f627052:R 7.26:1e46db691acc:R 8.0:e64a63d51382:C 9.16:af0174331110:R
9.26:e03959b6753e:N 9.29:022199046b2a:PC 9.31:9ddffed47484:P 10.1:4534c032da67:P 10.3:54dcf2355d24:C
11.1:e0c8126157fb:R 11.12:d850f96be2cd:R 11.40:a3dfc47c1398:R 11.51:a2bbfa1e5d36:PC
15.13:38cdb0c89402:C 15.18:927a32975f89:R 15.19:d480243c0620:R 15.21:76642183369f:N
15.32:4083e0896eb6:C 15.44:7b0c43d23e44:C 16.6:1003d2114d0c:R 16.14:f42922fe8582:P
16.21:9865fa1cac25:P 16.32:057c3b9da65f:C 18.1:722d0ab0fdf3:R 18.2:0e283af1a733:C
18.4:5d308324fea0:C 18.23:985cb849c63e:R 19.5:a4b044123690:P 19.6:2183d90b4893:C 19.7:c1eb10cfd1af:C
19.10:da733886f23f:R 19.11:21a546495e72:C 19.13:63f2fc02e1ed:C 19.14:a0a4d8facd91:PC
19.21:6ca6f356eba3:P 21.1:1480ead343a8:R 22.0:7e5c8bc7b08c:R 23.0:2ebfeb4c4756:R 23.4:9e65be6e4b8b:C
23.5:33a6cac4654c:C 24.1:4dace5d261c9:PN 24.7:16c743038cf3:R 24.9:9d47e60ffe3f:R
24.10:ffd7af19d5ef:R 24.19:6e18b17986cc:P 24.20:3f12960452f1:R 24.28:9281a86d6c52:R
24.33:c68f4bcfede1:R 26.18:8e2fbed155fa:P 26.39:1b599ddf0e51:R 27.1:73c9cb17b9a9:N
27.2:d9d5ec332620:PN 27.7:e7f8a5492a8c:R 28.0:f1baef39b95e:R 28.9:073fb484b6cf:R
28.12:c410c2ed2c34:C 28.14:fe644592f86c:P 28.18:dbffa321cb4d:P 28.19:5ceb69da23ea:C
28.20:ade56ef6ef03:P 28.22:b2c77c4fc5c2:C 28.25:93e4630ba3d5:PC 28.27:720a430b0ffd:C
29.2:9ef8fe16fd0f:C 29.3:6cead6545f1e:C 29.11:9c15afd5b9b9:C 29.14:3adbeb1e9c0d:C
30.4:067540d5b3c1:R 30.14:1bf5124b0470:R 30.21:46d243d0ccca:R 30.27:e839fff57207:R
31.5:51168097552e:C 31.8:3b69bef4b09c:P 31.10:27b1a73a58ca:P 31.11:a0fcedfbd499:R
31.14:8b974efc80ce:R 31.24:8a0557dcc737:R 32.0:62dd148a6721:P 34.1:1921cb1f36bb:R
35.4:2bae949182c7:C 35.6:89be25943789:C 35.7:66daebfe3059:R 35.8:324f6ddb1c49:C 35.11:3107201e8094:C
35.16:a861171b543d:C 35.18:f4267ae499cb:C 35.19:8a2f87573202:C 35.20:7621199f9b16:P
35.21:ea71aa10bde5:C 35.22:de958413fd7a:C 35.23:d7eef5a45d7e:C 35.24:95cf6bf16766:C
36.38:69dd74e68a52:C 37.3:126afb3d22be:C 37.4:5ad3661ed0bd:C 37.5:fd55c9ef80fb:C
37.8:c725c3dd4443:PC 37.11:7f514560d77b:C 57.0:6d60be5374aa:R 58.0:36385de3fbb2:PC
58.5:196a6ee1582d:R 59.0:b09872dccbd9:R 60.0:55d0dfb5c005:C 60.1:c4317a0a68f9:PC 61.1:1bb484db5327:R
61.7:13c0db76c102:P 61.14:69391db7ad19:P 61.30:5847910e4aa8:P 62.0:08a710f42a04:P
63.1:aa714ee9596b:C 63.2:719469ba0b96:C 63.4:f16b23127483:C 64.0:ac46def924b5:C 64.1:c82565ede965:PC
65.16:776742608584:R 65.17:7fb0b17f2793:R 65.26:3c491f1d6990:R 65.34:e58b8a097ca0:C
66.8:248ccbc69189:C 66.11:42f392c7c0a5:C 66.18:ccf9c81a0a82:P 68.0:7ababf920685:C
69.7:6a9340b5047d:R 69.8:df98b77e3c13:C 69.10:8233ba919a7e:P 69.19:7762994b3197:P
70.0:1e24256bb830:C 70.1:5c01737ad8c1:P 71.0:5ae05b4dc96c:P 72.1:bbc1d6611843:C 72.3:826f33c6fd58:P
72.15:089b506f7f04:C 72.19:2540819a10ca:R 72.27:beafedafb9cf:R 72.33:502ad26eff7a:P
72.38:3a6977801ea9:P 73.1:8aea66bc64f5:C 74.0:44cb614b3ed3:P 74.19:62cb280542d4:PC
74.25:2b4daa5595f2:R 74.34:a623cd1cad52:P 74.39:dab1f32b5185:PC 75.0:a53d2bae7b2a:C
75.1:7ab1fce14cc5:C 76.4:494f501e965f:C 76.7:40846bf4669e:C 76.13:91a8defb2332:PC
77.0:187b47c2337a:C 77.1:3b4c804c478a:C 77.5:ab9230a70007:C 77.7:011e7ecb28f9:C 78.1:98ec1e6bb9b3:C
79.0:3d245325573b:P 79.14:f6a0503c835f:R 79.19:9f5855fe208d:P 79.28:318efcec6738:P
80.0:43e052ca09e0:C 80.20:dbb5a1c3f0ca:R 80.31:e812f5df188f:N 80.32:4088631e38b2:N
81.4:44a2cee7245b:R 82.29:36d29bb0d56b:PC 83.1:b5e4ced5cfb1:PC 85.8:1b9efe49fcd7:P
85.10:00d2cae3b4a9:C 85.12:8dac83d058b2:P 86.4:72e2f189ccf7:R 88.0:c8e492b711cd:R
88.8:e0490007e2f7:C 88.10:e36db02b5fc3:P 88.11:d10580db7265:R 89.1:456ac17b0d95:P
89.4:91308cf202ae:PC 90.0:c613187829d5:R 90.5:74e9eb125c01:PC 90.12:f7325edb5be6:P
91.0:d8209e8145f4:P 91.8:760260a17350:P 91.9:827c5080427b:C 91.12:f12e13eefc43:P 92.0:0f11fc0ea951:P
92.1:ad35d7f5c27d:P 92.12:ca3b3ba6abd2:R 92.16:e89d3290dfb8:R 92.24:8ade22d76e3d:P
93.8:80da6e8f1050:PC 94.2:02b2183dee8d:PC 94.3:e52c7557e6cb:R 94.8:6f3b20f95f09:P
95.0:27e1035a2dbb:P 95.12:86b4849e5c74:P 95.14:e6caaf02899d:R 95.15:a9e838dc8be0:P
95.16:bccaf929c409:P 95.17:cba1d2830f1c:P 95.18:6509a136dbfd:C 96.3:3551c1f15d63:C
96.5:da80d5368eab:CN 96.7:ac5d2a7d97a8:C 96.25:64b7d595597d:R 98.0:a4b56b952184:P
98.10:3d0f7af2f31e:P 98.11:5584585c4623:P 98.21:793a1f9e91fb:R 98.23:ed9bd28029a0:PC
99.0:10e5937b7669:R 99.4:7bc2a3dfac61:C 99.5:fa9964feaa45:N 100.5:9a2bc1a18071:C
100.15:0476199fee73:P 100.16:6a6cb0a50ec2:P 100.25:7bd79ca73f15:N 100.26:2d1a9186f03f:R
100.28:a1ef1ef902d3:P 100.44:b32cd5b76d5a:P 101.1:3dcf5825dc4e:R 103.17:dd4a413c0c6f:C
103.18:372ef9a10783:C 103.19:503d8bc475b3:C 104.0:ebd904421624:P 105.0:3d04ba61494f:PC
106.0:fcfa63613782:C 108.21:8a162219cd92:C 108.28:b2494b7f0406:R 108.32:bbce98ab3699:P
109.15:8f8d873ef653:P 110.1:8b91cc7bf22c:R 111.0:4b5e9276693d:PN 111.17:ca3b3ba6abd2:R
111.19:e4bf5e25bf9b:N 112.0:f0dde526e953:R 112.18:ca3b3ba6abd2:R 112.26:3caabf77f518:R
113.12:b665f8c96131:P 113.19:0526a52a556f:P 114.8:bddb79cfeeaa:PC 115.0:29c2ffc09396:PN
115.5:56f5e0b5c166:R 116.1:7f7dabce9978:N 116.13:d04063a35c65:P 116.24:0526a52a556f:P
117.13:c4a577a0b57f:P 117.14:8904a4e3d0e0:P 117.17:8686f18b9b46:P 117.24:0526a52a556f:P
117.26:734ed76a73d2:P 117.27:7f47388308d2:R 117.28:60dc0b05fbe0:PC 117.30:564bf0505b6b:P
117.34:623f12013496:R 119.3:7334ac353125:P 123.1:4b39d86df0b8:C 125.1:0fa4e940b6fe:P
125.2:84113ca8ceef:P 125.3:b4ae06bd484c:P 127.1:4c5838646c20:R 127.12:d8fdcd87d03a:PC
127.13:a9be736edb70:C 127.14:8aa98fde7cc4:P 127.18:68f43816a4ed:R 127.22:fcf541fd0331:R
128.1:62c598ad3e29:R 130.0:bf99cda0093b:C 130.6:febe38481996:P 130.7:068c24a0ed2d:C
130.12:1727a96b1c9c:P 130.14:5d4f604003c2:C 130.15:e82a4813e372:P 130.27:184a691d5d6d:PC
130.29:c25f9b2043ac:C 130.30:4ade06de222f:C 130.37:e2a5d2888371:C 130.44:7b230a116d32:C
130.46:fc189574ae0e:C 131.3:37f9ef07ef90:C 131.15:7c5311e1be28:R 131.20:364390ec6cb2:C
131.27:a7f10393eaad:C 131.30:c2ffc7bbf118:C 131.31:ff0e4eab5513:C 132.6:5cf926bcb6c0:P
133.1:3b1c2f0f0b57:C 133.2:e77b9ccc121f:C 133.4:a0e87b8ee9e8:C 133.6:2da72001834a:C
134.0:a60522265576:C 135.0:5e714bc0d2da:C 135.1:1716d4d4c42c:R 135.10:0f8d3d5c1208:P
135.13:ecf473837b51:C 136.1:583156e18c78:P 136.5:afa72577a966:P 137.4:1a2c04fe0577:R
137.10:63e00338f365:P 137.12:70a3f5c514b3:C 137.14:33ddf48a7dd2:C 138.11:abaf47dcae0c:P
142.2:c265893232f7:P 142.4:a2b5361218ca:P 142.5:b5f75df7caa3:P 143.5:1e2c9ea93ca0:P
145.1:c4e298bd41e3:R 145.16:9245876ed5cc:R 145.24:b44719845d75:R 146.1:93b8a5e559ab:C
146.3:74beec4d90be:R 146.4:3bc2f54fff18:C 146.6:85da771e7452:F 147.0:532eda5b0534:R
147.6:2e68b96ae183:C 148.9:fe81f261dd1a:C 148.10:943429e3e6e9:C 150.2:2ec8d9f79d92:P
152.3:bdc9d4911d3e:R 154.3:c32cb95418bf:P 156.0:aa7d05d72341:N 158.0:821af3a22782:R
160.8:313d61350cf3:C 160.14:138d7404e113:R 160.16:b6cc713c8693:R 162.1:851415fb20a0:R
164.17:94e80e6be00a:P 168.0:b2bb87d966d4:P 168.11:a80db92fd7f2:P 168.22:598b27231d58:R
169.2:23a4f61d3584:R 169.8:1d8723983e83:R 170.2:06ea6f00462c:PC 170.3:b4812ce1d530:C
170.7:4c560fc24b8f:R 170.10:cd19d5af383b:R 170.11:4302abad51e0:P 171.0:fc4bb69c6a98:N
172.0:4a1d227fbbce:R 172.13:043174f224d1:P 174.6:5cf926bcb6c0:P 175.5:3b7067388118:R
175.7:611979d36d92:R 176.1:4ef479b5f55d:P 177.1:63fb6263c4fa:C 177.5:aaba791f1a06:C
178.52:435717426e58:P 178.55:465a6a6f2666:R 179.20:40cc400e014c:R 179.26:5c4bf42ee9bf:C
180.11:b5573cf46839:R 180.12:fc52863fdcd4:P 181.0:5d0e5c9bad37:R 182.13:90cfb22a1f5d:P
183.13:05c4bcfd9d39:P 183.17:a4836ea12d0f:C 183.21:d31c147358fa:C 183.35:68caa2939c43:C
184.3:80b1e2548b4a:P 185.1:0d6f6eff1b11:C 185.2:781ba5273ca2:R 185.7:304f2fa23d49:R
185.8:1dca51339480:R 185.10:2cd685ce7a39:P 186.1:fd9665042e3f:R 186.3:1e8dc456b08f:N
186.4:ea6b87501cac:N 186.5:e1ba3635a6a3:N 186.6:0715b6c80a34:N 186.8:ddfa28ecfb1d:PN
186.9:62f2ded00a76:R 186.10:2f5ff6026d6b:R 187.1:ec0fc0b09326:P 187.11:3a0de8d4e70c:C
187.14:12e6a400c5f0:R 189.22:ca3b3ba6abd2:R 190.4:bfbc3aabbde5:R 190.7:253ba6205aef:R
190.13:8b509aa73863:C 191.1:73710915f8a1:C 191.3:a6fb6b85f0e7:R 191.8:358d26cab4bf:R
191.10:05220927b8db:R 191.13:554ab470fba7:R 191.16:fff636952f3d:R 191.17:00679f2099fd:P
191.27:2a7efc4d8300:R 191.28:d31393c6e3c5:P 191.31:bb18d884b2cb:P 191.34:dc99b0fbcf89:R
193.0:40196f4e8c18:P 193.12:cb42afed5427:C 193.30:9d4f996f494c:R 193.39:f75c01a7c671:P
194.2:1a970ce132a8:P 196.0:def685ce5b7d:P 197.0:3271bfe6fbf4:P 198.1:77fadd6cdfbe:P
198.8:c61e685ba7bf:P 199.1:7c79a74986ee:P 199.12:59da8a819b2d:R 199.13:57c384544674:R
199.23:47f52bd94b70:R 199.31:9d4f996f494c:R 199.34:fe5d4d2c73f9:R 200.1:9b3e31f02750:C
200.5:19df218976c0:R 200.6:9a0e1d1eede5:R 200.10:1c7d155a957f:R 200.11:bd1fae11bd9b:R
200.13:6c071205334c:C 201.1:3f8c8c73b95e:P 204.1:8971b5334c7f:R 206.0:61b3d60c57ca:R
206.2:3721315ba46d:P 210.0:474a42ae16ff:R 210.1:19472aa29b0e:N 210.2:16e8e1271763:P
210.4:beaa3280f53a:P 210.8:e9bffd424c6b:P 210.10:a381225946ea:R 212.0:cde5c5208b06:P
212.12:799539611ec8:R 213.1:150f58cfb32f:P 214.0:1386da5dbe89:PFN 214.1:103f812563d5:R
215.1:f45e81e392c9:C 215.9:6f34f89cfc22:P 215.11:1904436ac81c:R 215.12:745825b510e4:R
215.22:6d91ef8c45a0:P 216.6:58c5b48bed23:R 216.9:ddb1cee37d94:R 217.0:83b2dbed276c:C
218.0:376bee020e7c:N 219.0:f158e449a845:N 219.9:42170c929fb7:R 219.10:145e84f1a956:R
219.11:2e47283f9d16:P 219.17:e86d750539c8:C 220.0:8822f2c69e93:C 220.10:3b386d03b897:R
220.19:ca3b3ba6abd2:R 220.20:22a8bb6a9ef3:R 221.0:a8ae109b9ce7:PN 221.2:3492198637c7:R
222.7:57b4a9b82225:R 222.13:0be4740cc6f9:P 222.14:e0220dc26cd1:R 225.9:eb95c2ca2b55:P
226.13:f7573de34897:C 226.17:c1718011af93:C 226.28:0409240d63f1:R 227.0:fbac0a6aa320:PC
228.0:b0b982332b46:P 230.17:ac3c7edd0ec2:R 230.22:c8f846d0905d:P 230.23:27b98c05a11f:R
230.25:7779916ee2f9:P 230.42:607ea8778ae4:P 230.46:ed89f31c8ba7:P 230.47:53f289e0e4af:P
230.50:f62c0ddaa7ef:P 230.54:051ef3024933:R 230.56:ed4ff6d14b60:R 230.59:7523cca88023:P
230.60:c46aaf3ccaa4:R 230.70:2412b39a7e42:R 230.77:b16f5b7a8bf6:P 230.88:5d74da568754:P
231.48:b374a7028b33:PC 232.0:83acae022f59:P 234.4:b33d6ce3cae2:P 234.5:e963103fe6f0:N
234.6:38d36004e3f1:N 235.1:fb8f548c80b3:C 235.12:0db9f6754a94:R 239.0:745eb972bffc:PFN
239.13:8f652dcfeb5a:R 239.16:23e7c1068845:R 239.26:97c4cf1f8bdb:R 239.31:e81f07bb7f22:R
239.41:7a125b6d18c9:R 239.44:fb6c61668604:P 239.47:42f4a51dbd91:C 239.48:66accf82c418:P
239.61:8956f4b8c495:P 239.68:a62cd7701b9e:P 239.79:474a1af65734:R 239.89:0933427bb31a:N
241.0:6677027d2e45:P 242.0:3c14ad023fb3:R 242.13:ca3b3ba6abd2:R 242.18:30d2ccb218ff:P
242.22:0aab958e5763:R 244.0:8c9c093690ce:C 244.12:ca3b3ba6abd2:R 244.20:7e50bb40ec24:R
245.1:9ff7a65984e7:C 245.2:051214f811a9:P 245.3:1568578025dd:N 245.4:38d36004e3f1:N
246.0:9daad44d352a:R 246.15:d0bd028d8ba8:P 246.18:67c0e5784d11:P 247.0:dac026353243:R
247.1:fdf7ba4018cf:R 247.2:81e78b3c3878:P 247.6:f6f6750de75b:R 247.12:465ad95a6e7b:R
247.16:5fccd451b888:C 247.17:6f0f791ac11e:R 248.1:15710f7374c4:P 248.13:7dbe300037f0:R
248.20:34489bc51f53:R 249.1:e0036eaf96ac:N 249.2:6e5315aba0d0:N 249.3:42cde6a78cac:PN
249.4:0d3fff68737a:N 249.11:cd681bad2839:N 249.12:7f977bcef157:N 249.13:0d4836b460cb:PN
249.14:0f991635f090:N 250.0:2a7c26a5976c:P 250.1:79622b5a09cc:R 250.5:369c95507779:P
251.0:b7b98af72725:PN 251.1:bd177fceda72:N 251.2:936f430f5f22:N 252.18:3af2195e60a0:R
252.22:1397828eb7f7:P 253.0:2195c3e57b05:P 253.4:79d3f9d1f7e3:R 253.5:a6deccc22205:R
253.6:0b83d5abfa9d:R 253.7:5ef208c2b000:P 254.0:e5f51192b33a:P 254.1:2cfd24f84aec:P
254.2:243a76a06925:P 255.0:44ef5daf73ea:P 255.1:7ab0fe4d1cec:R 255.2:3901b0c9345c:R
256.0:dfc4943ac8e3:R 256.1:5e9f96c7d1b5:R 257.0:365ea4c04b99:C 258.3:bd2d15154f0f:N
259.75:fb7e814d4925:N 259.80:36a4cfbfada3:N 262.0:86e18bc3ae56:C 263.1:a8116b09d9c6:PC
263.3:5b725f28b325:P 264.0:53821cda169e:R 264.4:1687c58c3c4e:C 265.19:56973582ca97:R
266.3:5118c9830271:R 267.10:31bbe9c6c55e:R 268.1:fe0794562062:R 269.0:6e410c6b3ea2:P
270.7:4462de4b067a:P 270.52:d96776d67a91:R 271.5:c5f24dc95c33:R 272.4:760c5edc343d:R
272.12:ce1ec913e33b:R 274.2:c016723eae32:P 275.1:3bf59d739d68:R 275.12:3bd64e458120:R
275.19:8f85897057ea:R 275.21:9387dca0cd75:R 275.24:2f47237f0bf2:R 275.30:695baae46b24:R
275.34:ed5efaf623fa:R 275.44:e573eaf643cd:R 275.48:db709e2ebf28:R 275.52:f61ecb8b1f17:R
275.59:ddfee65daae0:R 275.63:e943e3ebee07:R 275.70:8b1b3766751e:P 276.0:8c2c7ac9a45a:R
276.2:66b6aa8808b7:P 276.3:d7cf99d81980:N 279.1:5d9d9598146e:PC 279.9:e529805f9646:R
279.13:ff4c3ce24f6f:R 279.22:967fc008ee50:R 279.25:0bf3736f2917:P 279.34:f5832bf83efe:R
279.38:f0972dfe1c57:R 279.42:c325cfe235a6:R 279.49:56e26a0e6b3a:P 279.56:8e1c9cbfb695:P
279.64:9d4983ed8a88:R 279.71:eb2addd4237c:R 279.73:8b16bd94826c:R 279.76:2f077e235b00:R
279.78:189869116d09:P 279.89:fefcc3e6baaa:R 279.90:dbbaeb816bc3:C 279.95:2898117967ec:P
279.96:13ad53d53439:R 279.97:d531e737fb93:R 279.105:865b6fca6465:R 281.1:de12f3cb62ea:R
282.0:e9cc02205784:P 284.3:fb60d55314a1:C 284.15:c14a3ebac1e9:R 285.0:b25b4ea7d520:PC
286.0:ea55f3a358e2:C 286.1:9aabcbd297a6:P 286.4:d68f16115928:C 286.8:3c45e0ec8672:R
287.0:644699802daa:R 287.1:46728f2b7bf3:R 288.8:e9d362503978:R 288.9:8dbe5f2b1509:R
288.13:80db76a5ca61:R 289.0:5775f69e6a7b:R 290.0:096944b25b6a:N 290.10:02405ac11048:R
290.26:1b7c725dcfd0:R 290.27:3c98da7e7016:R 290.42:19238f4f786d:R 290.49:0b292479452f:R
290.85:04f50b7ce61b:C 291.1:81f3cec716ed:R 291.6:26be32a88660:R 292.10:0aae0d163829:P
292.15:946353792d4a:R 293.0:fd322fd1502d:C 293.17:030bff9d8f6a:P 295.8:f336cf3dc28d:P
295.14:f1aa6f1d430b:R 295.18:52ef838ce09f:R 296.0:e284f34e2ba3:C 297.0:9c708d634b4e:P
297.16:436e0e80e54f:R 298.9:66b76f82915c:R 299.2:13c4cb0556fa:R 299.6:e7d71ad4661a:R
302.13:2c1ad08aaf3d:P 302.21:1b69563d92e5:R 303.1:e4dcdc139277:R 303.4:0fec2922d7e3:R
303.5:3efd0ef22bc7:R 304.0:f47ce66a2eb6:R 304.1:ec3795d39637:P 304.2:adb92365f889:P
305.0:9b85289159bd:C 307.2:d5c5d72d114d:C 307.3:617c3bea870a:R 307.4:e9ecbdcbf3d6:N
307.5:38d36004e3f1:N 308.0:492990312d09:C 308.4:e14d1cdfef5c:P 308.6:46c278bab214:R
308.37:60a9ec0ce797:P 309.9:147f27d5b8f0:R 309.11:51464785a17f:C 309.39:b5e091bb6af3:C
309.42:e0d765d704b2:P 310.23:ede4cf2c989a:PC 310.25:b5e091bb6af3:C 310.26:abb5492e7455:N
310.28:e0d765d704b2:P 310.33:172826152724:PC 310.41:423918d5ae8f:C 311.13:52ef838ce09f:R
311.22:2f855de01a0e:C 311.23:2c94ef464d24:C 312.0:54ef7ff8cb16:F 312.21:978aa919924c:R
313.2:bdb0c7052956:P 313.4:38d535a33155:R 313.10:06d9c3fdff9e:R 314.2:c4441d076943:N
314.3:5c28e0967b22:C 315.8:1f07fbbbf112:C 315.9:52b8be9a67aa:R 315.12:ac234a986b6c:P
316.0:aa5f1b6c6916:R 316.13:1fe72dbc1189:R 316.15:dfb16146da80:P 316.17:a90bcc03fecb:P
317.0:62b1e3ea9c0b:PC 317.2:3b6751e5f72c:R 318.3:4116aa1d6da4:P 319.0:7cee083ef5bb:R
320.0:793bf3085ef4:F 321.10:1ac66a585f8d:R 321.17:42a19d57eb9c:P 321.19:e07a5da214d0:P
322.0:d505080d170e:R 322.6:4b1961ab325e:R 322.11:f871a3a8e132:R 322.12:060701ab3eb5:P
322.14:63d63ff84c2b:R 322.17:eec332b3c1c8:C 323.0:b5e9cb9cd2df:C 323.2:0424b108efae:P
323.3:d93a3e3f726b:P 323.4:4c060e7c0b2b:P 324.0:e42d5ef0aeda:P 324.4:89326f78f36c:N
324.11:1b8b13690409:P 324.17:216daf086662:P 324.19:12792c5fae23:P 324.21:5f8aa6f619cb:R
325.4:1468e5fac2cf:P 325.6:f6c184ef4a0a:C 325.8:23831a1f8ccb:C 326.11:01b5261e29b4:P
326.12:a5d4f45ca595:R 326.22:42a19d57eb9c:P 326.24:e07a5da214d0:P 326.28:107d366d282e:N
326.29:38d36004e3f1:N 327.0:c669d3be526f:C 327.10:8224c84a4509:R 327.11:d93374f9402d:PC
327.17:85a3e55dae2a:P 327.19:5a7a5c230993:P 327.21:d7dee7670c18:P 327.22:af24707b6a04:P
328.3:eaa00ac7c49f:P 328.4:402342faa99e:P 328.6:cc2d856f0ccf:R 328.8:b293df7f219c:P
328.9:461844e50a6e:R 329.0:cfc830f03a06:P 330.0:4ca15a87abcb:PN 330.1:93468efd36c0:R
331.0:5d577adb0b11:PN 332.5:f1cebc53dbfc:R 333.0:cbe584b73308:R 333.4:cc238f10e748:R
334.0:fd1ab0d907c0:P 334.1:e370ff0b09de:PC 335.68:9bc9d518c05a:N 343.14:5fe4311fbf8a:R
343.17:9f5ea213e819:C 343.18:10ddc973360f:C 343.19:45660a899434:C 343.20:2de1fd782758:C
344.0:1e9e19add23c:P 346.0:553803667897:P 347.0:c7c7307e1ccd:C 350.0:f6e3e1d704c5:C
354.0:8975b926ab81:C 355.0:a3e66a226c81:C 356.2:184cf31ac6bc:PCN 357.0:770b4b358290:R
358.0:0f3fb5833f85:R 358.1:f9d7391de5aa:P 359.2:cff318d4fa68:C 364.0:388906665ad5:R
369.0:868ee462e633:R 373.1:b1f6102d16c7:R 374.1:67a0a50b29a5:R 379.0:1160e542ee25:R
381.0:612278ceaba7:P 388.1:74d2cb19098f:PC 391.3:088f16257cc8:R 418.3:257403c556fa:N
418.6:4b2a6a20a290:N 434.0:05c3ad55275c:N 435.12:fc1d499a2503:P 435.13:2c11d84dc0d1:P
436.5:2bb9575a289e:R 438.5:5ea3ed1ad7a9:P 448.0:32a3f54f2223:R 455.1:ebfb8bd3c5ec:C
455.2:ebfb8bd3c5ec:C 455.10:ebfb8bd3c5ec:C 455.11:ebfb8bd3c5ec:C 455.20:ebfb8bd3c5ec:C
455.21:ebfb8bd3c5ec:C 455.31:ebfb8bd3c5ec:C 455.32:ebfb8bd3c5ec:C 455.33:ebfb8bd3c5ec:C
455.50:ebfb8bd3c5ec:C 455.51:ebfb8bd3c5ec:C 455.52:ebfb8bd3c5ec:C 455.60:ebfb8bd3c5ec:C
455.61:ebfb8bd3c5ec:C 455.62:ebfb8bd3c5ec:C 455.63:ebfb8bd3c5ec:C 455.81:ebfb8bd3c5ec:C
455.82:ebfb8bd3c5ec:C 455.83:ebfb8bd3c5ec:C 455.91:ebfb8bd3c5ec:C 455.92:ebfb8bd3c5ec:C
455.93:ebfb8bd3c5ec:C 455.94:ebfb8bd3c5ec:C 455.110:ebfb8bd3c5ec:C 455.111:ebfb8bd3c5ec:C
455.112:ebfb8bd3c5ec:C 455.113:ebfb8bd3c5ec:C 455.120:ebfb8bd3c5ec:C 455.121:ebfb8bd3c5ec:C
455.122:ebfb8bd3c5ec:C 455.123:ebfb8bd3c5ec:C 455.124:ebfb8bd3c5ec:C 456.2:62adc260e5bb:C
456.6:62adc260e5bb:C 456.103:62adc260e5bb:C 456.152:62adc260e5bb:C 456.160:62adc260e5bb:C
456.251:62adc260e5bb:C 456.294:62adc260e5bb:C 456.300:62adc260e5bb:C 456.303:62adc260e5bb:C
456.384:62adc260e5bb:C 456.397:62adc260e5bb:C 456.398:62adc260e5bb:C 456.401:62adc260e5bb:C
456.449:62adc260e5bb:C 456.458:62adc260e5bb:C 456.469:62adc260e5bb:C 456.542:62adc260e5bb:C
456.543:62adc260e5bb:C 456.550:62adc260e5bb:C 456.551:62adc260e5bb:C 456.606:62adc260e5bb:C
456.609:62adc260e5bb:C 456.630:62adc260e5bb:C 456.643:62adc260e5bb:C 458.1:d4ce9fe5ef7d:C
458.2:d4ce9fe5ef7d:C 458.20:d4ce9fe5ef7d:C 458.21:d4ce9fe5ef7d:C 458.31:d4ce9fe5ef7d:C
458.32:d4ce9fe5ef7d:C 458.33:d4ce9fe5ef7d:C 458.50:d4ce9fe5ef7d:C 458.51:d4ce9fe5ef7d:C
458.52:d4ce9fe5ef7d:C 458.60:d4ce9fe5ef7d:C 458.61:d4ce9fe5ef7d:C 458.62:d4ce9fe5ef7d:C
458.63:d4ce9fe5ef7d:C 458.81:d4ce9fe5ef7d:C 458.82:d4ce9fe5ef7d:C 458.83:d4ce9fe5ef7d:C
458.91:d4ce9fe5ef7d:C 458.92:d4ce9fe5ef7d:C 458.93:d4ce9fe5ef7d:C 458.94:d4ce9fe5ef7d:C
458.110:d4ce9fe5ef7d:C 458.111:d4ce9fe5ef7d:C 458.112:d4ce9fe5ef7d:C 458.113:d4ce9fe5ef7d:C
458.120:d4ce9fe5ef7d:C 458.121:d4ce9fe5ef7d:C 458.122:d4ce9fe5ef7d:C 458.123:d4ce9fe5ef7d:C
458.124:d4ce9fe5ef7d:C 459.3:28205493d33b:R
"""

ACCEPTED = {}
for _token in _ROWS.split():
    _key, _digest, _why = _token.split(':')
    _entry, _string = _key.split('.')
    ACCEPTED[(int(_entry), int(_string))] = (_digest, _why)
