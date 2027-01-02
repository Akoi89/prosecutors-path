# -*- coding: utf-8 -*-
"""Build checks against fixed-buffer overflows, computed from the BUILT bytes.

The port's data can outgrow a fixed buffer in the game without any visible
error at build time. A static trace of the DS program code (arm9 and all 46
overlays) followed every loader and text buffer in the engine; none overflows
today, and checks a to e keep it that
way (f is the Logic keyword cards, g the bag model texture, h the room names, i the opening card,
j the evidence icons, k the nameplates, l the marker letters, m the item pictures, n the menu button,
o the Bigg Building pictures, p the map pieces and plans, q the nurse's cap, s the background signs,
t the location-card boxes).
They read jpn/spt.bin, jpn/idlocal.bin, com/cutdata.bin,
jpn/logic_keyword_local.bin, jpn/modelitemlocal.bin, jpn/cutobj_local.bin, jpn/opening_local.bin and
com/idcom.bin out of the finished ROM (after the last step that writes any of them), compare idlocal,
the logic cards, the model file, cutobj_local, the opening file and idcom with the fan's, and RAISE
BufCheckError naming the entry and the
numbers. Every check raises an exception (so it also runs under python -O).

a. spt need. The field engine loads a script entry into a fixed 0x2000-byte
   buffer sized 0xC + ncnt*8 + 2*(longest+1) with no clamp. The size is taken
   from the header's "longest" hint; the row table's own longest row is
   checked the same way, so a lying hint cannot hide a long row. Entry 342 is
   byte-identical to the fan's and goes through an exact-size loader, so it
   is the one exemption.
b. text box length. The arm9 text interpreter appends every plain unit of a
   box (opener {E100}/{E101} up to {E102}/{E104}, or the end of the row) to
   the per-box buffer with no bound; the proven room is 398 units, so a box
   over 200 units is refused. The port's longest today is 110. Plain text
   that follows a close code (or starts a row) with no new opener is counted
   too, as a "loose run" between any two of the four codes; no limit is known
   for it (the fan has runs of 761 units), so it is reported in the log line,
   never failed.
c. exam rows. Entries 453-458 (the examination contexts) have 0x80-byte
   buffers, 64 units, and their rows are plain text with no box opener; a
   row over 63 plain units is refused.
d. idlocal sizes. Every idlocal entry decodes to the size the fan's does,
   except entry 25 (the Mind Chess banner, 768 -> 896 tiles), which is also
   decoded in full and must match its own size field, and its stored size
   must stay under 16 KB (9,008 bytes today; the literal-only form is 45,064
   and needs a 45 KB temporary buffer on top of its 40 KB destination).
   Entry 172 (the Promise Notebook title strip, stored as real LZ11 and 410 bytes where the fan's
   slot held 352) must decode inside its stored bytes, and may not be stored in more bytes than
   the literal-only form of its decoded size (the form the 119 other redrawn strips ship in:
   size + size/8 rounded up + 4, 1,480 for these 1,312 bytes).
e. cutdata slot 47. The cut-record loader appends matching records to a
   16-entry array; the slot may hold at most 16 records and 1604 decoded
   bytes (the fan's largest slot).
f. logic keyword cards. Every rewritten card keeps the fan's decoded size, declares it in both the
   table and its LZ11 header, and is stored no larger than the literal-only form (the form every
   rewritten card has had since 1.8.5; the fan's own stored sizes are smaller, and this file's
   loader sizes its buffer from the decoded size, so it is not the idlocal case); check_logic_names
   requires the six punctuation-matched slots to be rewritten. Cards 242, 244 and 246 (banners) have six 32x16 OBJs, 1536 bytes of
   tiles, but the fan's RGCN declares 1280 and stores its phrase tail after the declared
   data; the game shows those bytes. Read from the built jpn/logic_keyword_local.bin: every
   card's OBJs must lie inside the bytes the RGCN part holds, and a card whose OBJs reach
   past the declared data must have been rewritten, with a tail different from the fan's.
g. bag model texture. Entry 1 of jpn/modelitemlocal.bin (the BTX0 with texture bag_01, which
   bag_tex.py redraws) must decode to the fan's size, be stored in no more bytes than the
   fan's, and every other entry must be the fan's bytes.
h. room names. Entries 321, 324 and 327 of jpn/idlocal.bin and entry 10 of
   jpn/cutobj_local.bin (tools/room_names.py re-letters them in place) must decode to exactly
   the fan's size, their stream header must agree with the table, and each must be stored in no
   more bytes than the fan's entry; every cutobj_local entry outside CUTOBJ_CHANGED (2 4 6 8 10 12 16
   18 20 22 24 26: the room names, Bigg Building, the city map patches, the marker letters and the
   floor plans) must be byte for byte the fan's.
i. opening card. jpn/opening_local.bin entries 13 (RGCN, which opening_card.py redraws) and 14
   (RLCN) are read by the sprite bundle loader into a buffer of the table's decoded size, through
   a temporary copy of the stored entry. Every table field must be the fan's (decoded sizes and
   compression flags), entry 13 must be an LZ11 stream decoding to an RGCN of that size and be
   stored in no more bytes than the fan's, entry 14 must stay uncompressed, and every other entry
   except 0 (the splash title tiles title_text.py rewrites) must decode to the fan's bytes.
j. evidence icons. com/idcom.bin entries 281, 573 and 575 (the business card and the victim's
   letter, redrawn by idcom_icons.py, with their palette entries 280, 572 and 574; and, with the
   item pictures, 327 the weight, 485 487 489 735 737 the bottle labels, 539 541 547 549 the ticket and pamphlet) are written in
   place: the file is as long as the fan's, its whole table is the fan's, every other entry is
   the fan's bytes, each icon decodes to the fan's size and its LZ11 stream fits in the bytes the
   fan's entry held (so it is stored in no more than the fan's), only the tile data of an icon
   and only the 16 colours of a palette differ from the fan's, and no pixel is index 0 (the
   transparent key, which would punch a hole in the sprite). Entries 951 and 953 (the nurse's portrait
   icons, tools/props_bust.py) are exempt here and checked by check q; their palettes 950 and 952 stay
   the fan's bytes.
   Exception (IDCOM_GROW: 483 519 563, the notebook, the licence and the law-office card): these may be stored larger
   than the fan's, and then the whole file is laid out again (idcom_icons.relayout). The table must keep its slot
   count and every size field, start right after itself, end with the slot (file length, 0), list the entries in the
   fan's order, keep every offset's value mod 4; every entry that is not an icon must be the fan's bytes, moved; a grown icon must still decode to the
   fan's size and no more than 2,320 bytes (the block the column +8 icons are read into, sized from entry 129).
k. nameplates. The 28 redrawn dialogue nameplates (idlocal entries of plates.PLATES, stored as real LZ11,
   not the literal-only form of 1.11.1) keep the fan's decoded size (the table field is the fan's), are LZ11 streams that
   declare and decode to that size, differ from the fan's decoded entry only inside the tile data,
   and are stored in no more bytes than the fan's slot, except the entries of PLATE_STORED_OVER, which
   are measured, listed, and bounded by that number and by the literal-only form (the form the
   1.11.1 plates shipped in, 708 bytes). Every other nameplate slot (27-86) is the fan's bytes.
l. marker letters. jpn/cutobj_local.bin entries MARKER_CUTOBJ (tools/marker_letters.py: the letter in
   the round character markers) keep the fan's table field, are real LZ11 streams that decode to the
   fan's size and are stored in no more bytes than the fan's entry; in the entries that only this step
   changes, every byte before and after the 4bpp tile data is the fan's and the tile data is as long
   as the fan's; every cutobj_local entry outside CUTOBJ_CHANGED (2 4 6 8 10 12 16 18 20 22 24 26: the room
   names' entry 10, the plans' entry 12, the city map's entries 18 and 26, and the marker letters' ten) is the
   fan's bytes.
m. item pictures. jpn/upcut_local.bin entries ITEM_UPCUT and ITEM_UPCUT_BIG (tools/item_pics.py, tools/cg_names.py)
   keep the fan's table field (and stay under the UPCUT_FIXED_CAP picture buffer), are real LZ11 streams that
   declare and decode to that size, are stored in no more bytes than the fan's entry (ITEM_UPCUT_BIG, the contest
   venue's plan 100 and the keycard log pictures 210 and 242, are exempt from that one rule), keep the fan's palette entry and differ from the fan's
   picture only inside the tile data; com/logic_keyword.bin entries LOGIC_ICON_ENTRIES as in j.
n. menu button. jpn/idlocal.bin entry 357 (tools/menu_button.py) keeps the fan's table field, is a real LZ11 stream
   stored in no more bytes than the fan's and differs from it only in its tile data; 356 and 358 are the fan's bytes.
o. Bigg Building. jpn/idlocal.bin entries BIGG_IDLOCAL, jpn/upcut_local.bin entries BIGG_UPCUT and
   jpn/cutobj_local.bin entries BIGG_CUTOBJ and PATCH_CUTOBJ (tools/bigg_building.py: the tower's name on the place
   cards, the city map and the cross-section pictures; tools/city_labels.py, tools/city_patches.py: Capcom's
   wording on the city map, its highlight patches, the room label and the 50th floor strip) keep the fan's table field, are real LZ11
   streams that decode to the fan's size and are stored in no more bytes than the fan's entry; the
   other cutobj_local entries are the fan's bytes except the ones in CUTOBJ_CHANGED (2 4 6 8 10 12 16 18 20 22 24 26).
p. map pieces and plans in Capcom's wording. The jpn/idlocal.bin entries PLAN_IDLOCAL and the
   jpn/upcut_local.bin entries PLAN_UPCUT (tools/plan_labels.py re-letters them in place) must decode to exactly the fan's size with
   the fan's table field, be real LZ11 streams whose header agrees with the table, and be stored
   in no more bytes than the fan's entry (entries in PLAN_LARGER and PLAN_UP_LARGER: the slot may hold the
   literal-only form of the decoded size plus 3 alignment bytes; idlocal entry 172's bound is the literal-only form
   alone, without the 3). upcut_local entries must also decode
   to no more than the 0x2F000 picture block the loader trace found, and a raw palette entry
   after a plan picture is the fan's bytes. The jpn/cutobj_local.bin entries PLAN_CUTOBJ (the Autumn cloud of
   the Zodiac Hall plan) keep the fan's table field and decoded size, are stored in no more bytes than the
   fan's, and differ from the fan's decoded entry only inside the 4bpp tile data.
q. the nurse's cap. tools/props_bust.py redraws the tile data of com/bustup.bin 252, 253, 254, 255 and 264
   (OAM sprite banks, palettes 251 and 263) and of com/idcom.bin 951 and 953 (portrait icons, palettes
   950 and 952), written in place. com/bustup.bin is as long as the fan's, its whole table is the fan's and
   every other entry is the fan's bytes. com/idcom.bin may have been laid out again by the item icons (check j):
   there 951 and 953 keep the fan's table field and a slot of the fan's size, and check j, which counts them among
   the entries it lets differ, proves the layout and that every other entry is the fan's bytes. Each entry is an LZ11 stream whose declared size is the table's, decodes to the fan's size and
   fits in the bytes the fan's entry held, only its RGCN tile data differs from the fan's, and no tile
   byte the fan drew becomes index 0 (the transparent key). Neither container's loader was traced for
   these entries, so the stored size stays at or under the fan's.
s. background signs. The pictures tools/props.py redraws (SIGN_ENTRIES: com/mapbg.bin, com/logicbg.bin,
   com/upcut.bin, jpn/upcut_local.bin) are written in place: each file is as long as the fan's, its whole table is the
   fan's, every other entry (the palettes included) is the fan's bytes, each picture is an LZ11 stream
   that decodes to the fan's size, whose stream fits in the bytes the fan's entry held, and only the
   pixel data of its RGCN differs from the fan's. These containers are not idlocal or idcom (whose
   loaders decode into an exact-size heap buffer through a freed temporary); their loaders were not
   traced, so the stored size stays at or under the fan's. jpn/upcut_local.bin is rebuilt by
   tools/cg_art.py first, so there only the sign entries are compared: table field the fan's, slot of
   the fan's size, the stream decoding inside it, and only pixel data changed.
t. location-card boxes. A box opened by {E101}<FFFF> (the location and date cards) must not be closed straight away by
   {E102}, nor hold only blanks, line breaks, {E106} or {E104} before one (a box closed by {E104} is refused only when
   nothing at all follows in the row: {E104} advances by itself, and the fan has such a card, entry 64 row 1): that is an empty box which waits for A, and the Begin Investigation banner on the top screen freezes behind it
   (issue 6, 1.11.5, spt entry 4 string 4). The fan and the retail Japanese script close none that way (0 of 1,515 and 0 of
   1,561), so the count in jpn/spt.bin must be 0 (tools/dstext.py _card_box_open_after_text keeps convert() from adding one).
u. script file against the fan's. Every slot that is not a script, and the exempt entry 342, is the fan's bytes; no two
   slots share or overlap their bytes; a slot is empty only where the fan's is; no row runs outside its entry unless the
   fan's same row does.
v. description rows (banks 395 and 432): at most 4 lines a row (the field), each at most 63 plain units (the 0x80-byte
   buffer pattern of the exam text, taken per line: the fan's own rows run to 115 units). The longest today are 32 and 33.
w. cutdata, every slot: 20 + 44 * records bytes; every slot but 47 decodes to the fan's; no two slots share an offset.
x. sweep of the picture containers (SWEEP): the fan's table size fields (idlocal 25 pinned), every changed entry decodes
   in full (lz11.decompress returns a short result for a cut stream without raising), the graphic headers are the fan's
   (idlocal 25: pinned), and, outside upcut_local, no entry holds a new run of zeros over 35% of its size. Every file the
   port does not rewrite is the fan's byte for byte. An entry no step redraws (REDRAWN) is the fan's. A redrawn
   picture is not blank (MOST_ONE_VALUE, FLAT_PARTS) and a redrawn palette does not turn its picture black (BLACK_MORE).
y. (run_final only, on the finished ROM) kenji2_sound.sdat: the fan's SYMB and INFO blocks, exactly the SOUND_CHANGED
   files changed and all of them sample archives, their sizes, sample lengths, loop flags and rates, no sample mostly
   one value; the banner's CRC, icon and titles; arm7 and the overlays the fan's, arm9 the fan's with the picture decoder guard.
z. idlocal 25, "Commence": no letter fill on the column where its two halves meet (see check_commence).
NOT checked, because nothing independent says what they should be: the pixels of the pictures the build draws and the
sound of the samples. A wrong picture that is not blank, or wrong audio that is not silent, passes.
"""
import collections
import hashlib
import itertools
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lz11
from spt import all_strings, parse
from rowsplit import ARITY

SPT_LIMIT = 0x2000
SPT_EXEMPT = (342,)
BOX_LIMIT = 200
EXAM_ENTRIES = (453, 454, 455, 456, 457, 458)
EXAM_ROW_LIMIT = 63
IDLOCAL_SIZE_EXCEPTIONS = (25,)
IDLOCAL_25_STORED_MAX = 16 * 1024
IDLOCAL_STORED_BOUNDED = (172,)      # title strips stored as real LZ11: no larger than the literal-only form
CUT_SLOT = 47
CUT_MAX_RECORDS = 16
CUT_MAX_DSIZE = 1604
MODEL_ENTRY = 1
# Logic keyword slots whose Capcom name the build must draw: the six whose description differs from
# Capcom's by a comma (tools/logic_names.py ignores punctuation since 1.11.1). Cards are entries
# slot + 1 (style A) and slot + 135 (style B).
LOGIC_PUNCT_SLOTS = (40, 56, 59, 60, 117, 120)
LOGIC_PUNCT_ENTRIES = tuple(sorted([k + 1 for k in LOGIC_PUNCT_SLOTS] + [k + 135 for k in LOGIC_PUNCT_SLOTS]))
ROOM_IDLOCAL = (321, 324, 327)
ROOM_CUTOBJ = 10
BIGG_IDLOCAL = (328, 331, 334, 337, 340, 343)
BIGG_UPCUT = (208, 244, 246, 264, 278, 280, 282)
BIGG_CUTOBJ = 26
MARKER_CUTOBJ = (2, 4, 6, 8, 10, 16, 20, 22, 24, 26)      # entries whose marker letters marker_letters.py redraws
PATCH_CUTOBJ = 18                                      # the city map's highlight patches (tools/city_patches.py)
# map pieces and floor plans re-lettered in Capcom's wording (tools/plan_labels.py, check p)
PLAN_IDLOCAL = (282, 285, 288, 291, 294, 297, 300, 303, 306, 309, 312, 315, 318, 321, 324, 327, 328, 337, 340, 343, 346, 349, 352)      # 309 is only redrawn with plan_labels.LARGER
PLAN_UPCUT = (36, 40, 48, 52, 78, 80, 82, 102, 114, 116, 238)   # the plan pictures of jpn/upcut_local.bin (RGCN entries; the palette is entry + 1)
PLAN_LARGER = (282, 285, 303, 309)      # idlocal entries allowed up to the literal-only form of their decoded size (plan_labels.LARGER)
PLAN_CUTOBJ = (12,)      # jpn/cutobj_local.bin entries plan_labels re-letters (the Autumn cloud of the Zodiac Hall plan): tile data only, stored <= fan
PLAN_UP_LARGER = (36, 48, 78)      # the same for jpn/upcut_local.bin (plan_labels.UP_LARGER; fixed 0x2F000 block, decoded size only)
UPCUT_BLOCK = 0x2F000      # the fixed picture block the cut table's column 1 entries of upcut_local are decoded into
# the nurse's cap (tools/props_bust.py): container -> {entry: palette entry}
NURSE_ENTRIES = {
    'com/bustup.bin': {252: 251, 253: 251, 254: 251, 255: 251, 264: 263},
    'com/idcom.bin': {951: 950, 953: 952},
}
# background pictures tools/props.py redraws: container -> {picture entry: palette entry}
SIGN_ENTRIES = {
    'com/mapbg.bin': {10: 11, 20: 21, 22: 23, 30: 31, 54: 55, 56: 57, 60: 61},
    'com/logicbg.bin': {14: 15, 34: 35},
    'com/upcut.bin': {128: 129, 318: 319, 388: 389, 392: 393, 400: 401, 406: 407, 408: 409},
    'jpn/upcut_local.bin': {42: 43, 206: 207, 234: 235},
}
# containers the port rebuilds before the signs step (tools/cg_art.py rewrites jpn/upcut_local.bin): only
# the sign entries are compared with the fan's, each in a slot of exactly the fan's size
SIGN_REBUILT = ('jpn/upcut_local.bin',)
# every cutobj_local entry some step changes; checks h, l, o and p require every other entry to be the fan's bytes
CUTOBJ_CHANGED = tuple(sorted(set((ROOM_CUTOBJ, BIGG_CUTOBJ, PATCH_CUTOBJ) + MARKER_CUTOBJ + PLAN_CUTOBJ)))
OPENING_GFX, OPENING_PAL = 13, 14
OPENING_FREE = (0,)            # the splash title tiles, rewritten by title_text.py
ICON_ENTRIES = {281: 280, 327: 326, 137: 136, 485: 484, 403: 402, 405: 404, 451: 450, 453: 452, 479: 478, 481: 480, 487: 486, 489: 488, 539: 538, 541: 540, 547: 546, 549: 548, 555: 554, 557: 556, 573: 572, 575: 574, 735: 734, 737: 736,
                483: 482, 519: 518, 563: 562}      # icon entry -> its palette entry
# com/idcom.bin icons that may be stored larger than the fan's (the container is then laid out again, tools/idcom_icons.py
# relayout): column +8 icons of the arm9 record table, read into a block sized from idcom entry 129 (a static trace of the loaders), so
# their DECODED size may not exceed 2,320 bytes; the decoded size must be the fan's (every fixed buffer sees only that)
IDCOM_GROW = {483: 2320, 519: 2320, 563: 2320}
LOGIC_ICON_ENTRIES = {82: 83, 92: 93, 192: 193}      # com/logic_keyword.bin icon entry -> its palette entry (tools/item_pics.py)
MENU_TILES, MENU_OTHERS = 357, (356, 358)      # jpn/idlocal.bin: the partner card's tiles, and its cells and palette
ITEM_UPCUT = (2, 6, 20, 54, 58, 60, 66, 84, 86, 96, 104, 106, 134, 136, 200, 216, 224, 226, 274, 276)      # jpn/upcut_local.bin pictures tools/item_pics.py re-letters; the palette is entry + 1
# upcut_local pictures drawn by cg_names.py (the contest venue's plan and the keycard log tables): stored literal-only, larger than the fan's stream, which
# the loader allows as long as the decoded size is the fan's; checked by check m like the others, minus the stored-size rule
ITEM_UPCUT_BIG = (100, 210, 242)
NEWS_ENTRY = 216               # the Breaking News picture; its palette takes new colours in these slots only
NEWS_PAL_SLOTS = (1, 12, 25, 64, 67, 83, 98, 103, 106, 114, 119, 139, 148, 161, 175, 198, 205, 218, 220, 241, 255)
UPCUT_FIXED_CAP = 0x2F000      # the picture buffer the cut table's column 1 pictures are streamed into

PLATE_FIRST, PLATE_LAST = 27, 86
# nameplates whose real LZ11 stream cannot fit the fan's slot (dense ink compresses worse than the
# fan's drawing): entry -> the most stored bytes it may take. The slots are 192-256 bytes; these five
# exceed theirs by 4 to 8 bytes (50 Carcerato 232 of 224, 51 Laguarde 228 of 224, 55 Shaun 200 of
# 192, 63 Excelsius 228 of 224, 66 Ringer 200 of 192). The 1.11.1 plates were all stored literal-only
# at 708 bytes and ran, so every one of these is far inside the proven form.
PLATE_STORED_OVER = {50: 232, 51: 228, 55: 200, 63: 228, 66: 200}

OPEN = (0xE100, 0xE101)
CLOSE = (0xE102, 0xE104)


class BufCheckError(ValueError):
    pass


def _table(d):
    """(offset, size field) for every slot of an archive whose table is
    u32 offset, u32 size at the front (spt, idlocal, cutdata)."""
    if len(d) < 8:
        raise BufCheckError('archive is %d bytes, too short for a table' % len(d))
    n = struct.unpack_from('<I', d, 0)[0] // 8
    if n * 8 > len(d):
        raise BufCheckError('archive table of %d slots does not fit in %d bytes' % (n, len(d)))
    return [struct.unpack_from('<II', d, i * 8) for i in range(n)]


def spt_entries(d):
    """{entry index: bytes} for every non-empty slot of a jpn/spt.bin."""
    out = {}
    for i, (o, l) in enumerate(_table(d)):
        if l:
            if o + l > len(d):
                raise BufCheckError('spt entry %d runs past the end of the file' % i)
            out[i] = d[o:o + l]
    return out


def _is_spt(ent):
    return len(ent) >= 12 and ent[:4] == b' TPS'


def spt_need(ent):
    """(hint need, record-table need, header longest, record longest) for an
    SPT entry, all from the built bytes. need = 0xC + ncnt*8 + 2*(longest+1),
    the size the engine reads into its buffer."""
    ncnt, hint = struct.unpack_from('<HH', ent, 6)
    if 0xC + 8 * ncnt > len(ent):
        raise BufCheckError('spt row table of %d rows does not fit in %d bytes' % (ncnt, len(ent)))
    real = max(struct.unpack_from('<H', ent, 0xC + 8 * r + 2)[0] for r in range(ncnt)) if ncnt else 0
    base = 0xC + ncnt * 8
    return base + 2 * (hint + 1), base + 2 * (real + 1), hint, real


# the script entries of jpn/spt.bin (443 of them, the fan's and every build's alike): each must be there and be a script
SPT_SCRIPTS = tuple(i for a, b in ((0, 0), (2, 2), (4, 16), (18, 19), (21, 37), (52, 337), (339, 395), (397, 432), (434, 463))
                    for i in range(a, b + 1))


def check_spt_need(entries):
    """Check a. -> (worst entry, worst need, exempt needs {entry: need}, count)."""
    gone = [i for i in SPT_SCRIPTS if not _is_spt(entries.get(i, b''))]
    if gone:
        raise BufCheckError('spt entry %d is missing, emptied or not a script (%d such entries)' % (gone[0], len(gone)))
    worst = (None, 0)
    exempt = {}
    count = 0
    for i in sorted(entries):
        ent = entries[i]
        if not _is_spt(ent):
            continue
        count += 1
        by_hint, by_rec, hint, real = spt_need(ent)
        need = max(by_hint, by_rec)
        if i in SPT_EXEMPT:
            exempt[i] = need
            continue
        if need > SPT_LIMIT:
            raise BufCheckError(
                'spt entry %d needs %#x bytes (header longest %d -> %#x, longest row %d -> %#x), '
                'over the %#x script buffer' % (i, need, hint, by_hint, real, by_rec, SPT_LIMIT))
        if need > worst[1]:
            worst = (i, need)
    return worst[0], worst[1], exempt, count


def _skip_code(v):
    return 0xE000 <= v <= 0xF8FF


def text_runs(u):
    """Yield (opened, units) for every run of plain text in a row, a run being
    the non-control units (control codes and their arguments excluded)
    between two of {E100}, {E101}, {E102}, {E104}, or a row edge. `opened` is
    True for a run that starts at an opener {E100}/{E101}, that is a text
    box; False for a loose run that starts at the row start or after a close
    code. Empty runs are not yielded."""
    i, opened, app = 0, False, 0
    while i < len(u):
        v = u[i]
        if _skip_code(v):
            if v in OPEN or v in CLOSE:
                if app:
                    yield opened, app
                opened, app = v in OPEN, 0
            i += 1 + ARITY.get(v, 0)
        else:
            app += 1
            i += 1
    if app:
        yield opened, app


def plain_units(u):
    """Non-control units of a row, arguments of control codes excluded."""
    i, n = 0, 0
    while i < len(u):
        v = u[i]
        if _skip_code(v):
            i += 1 + ARITY.get(v, 0)
        else:
            n += 1
            i += 1
    return n


def check_boxes(entries):
    """Check b. -> (max units in one box, (entry, row) of it, boxes counted,
    max units in one loose run, (entry, row) of it). Only boxes are limited."""
    best, where, boxes = 0, None, 0
    lbest, lwhere = 0, None
    for i in sorted(entries):
        ent = entries[i]
        if not _is_spt(ent):
            continue
        for r, _a, _ln, u in all_strings(ent, ds=True):
            for opened, app in text_runs(u):
                if not opened:
                    if app > lbest:
                        lbest, lwhere = app, (i, r)
                    continue
                boxes += 1
                if app > BOX_LIMIT:
                    raise BufCheckError('spt entry %d row %d holds a text box of %d units, over the %d limit'
                                        % (i, r, app, BOX_LIMIT))
                if app > best:
                    best, where = app, (i, r)
    return best, where, boxes, lbest, lwhere


def check_card_boxes(entries):
    """Check t. -> (number of {E101}<FFFF> boxes, number closed straight away). Raises when any {E101}<FFFF> is
    followed at once by {E102}: an empty box that waits for a button press (issue 6)."""
    cards, bad = 0, []
    blank = (0x20, 0x0A, 0x3000)
    for i in sorted(entries):
        ent = entries[i]
        if not _is_spt(ent):
            continue
        for r, _a, _ln, u in all_strings(ent, ds=True):
            for k in range(len(u) - 3):
                if u[k] == 0xE101 and u[k + 1] == 0xFFFF:
                    cards += 1
                    j = k + 3                   # past {E101} <FFFF>: blanks, pauses and {E104} show nothing
                    while j < len(u) and (u[j] in blank or u[j] in (0xE104, 0xE106)):
                        j += 1 if u[j] in blank else 1 + ARITY.get(u[j], 0)
                    if (j < len(u) and u[j] == 0xE102) or (j >= len(u) and 0xE104 in u[k + 3:]):
                        bad.append((i, r))
    if bad:
        raise BufCheckError('spt %d {E101}<FFFF> box(es) closed straight away by {E102} (an empty box that waits for A), '
                            'first at entry %d row %d; the count must be 0' % (len(bad), bad[0][0], bad[0][1]))
    return cards, len(bad)


def check_exam_rows(entries):
    """Check c. -> (max plain units in a row, (entry, row) of it)."""
    best, where = 0, None
    for i in EXAM_ENTRIES:
        ent = entries.get(i)
        if ent is None or not _is_spt(ent):
            raise BufCheckError('exam context entry %d is missing or not a script' % i)
        for r, _a, _ln, u in all_strings(ent, ds=True):
            n = plain_units(u)
            if n > EXAM_ROW_LIMIT:
                raise BufCheckError('exam entry %d row %d has %d plain units, over the %d limit'
                                    % (i, r, n, EXAM_ROW_LIMIT))
            if n > best:
                best, where = n, (i, r)
    return best, where


def _decode(b, what):
    """lz11.decompress, with a malformed stream reported as a BufCheckError."""
    try:
        return lz11.decompress(b)
    except (IndexError, ValueError) as e:
        raise BufCheckError('%s: the LZ11 stream does not decode (%s)' % (what, e))


def _stream_size(b):
    """Decoded size an LZ11 stream declares in its own header."""
    if b[:1] != b'\x11' or len(b) < 4:
        raise BufCheckError('not an LZ11 stream (starts %r)' % (b[:4],))
    n = int.from_bytes(b[1:4], 'little')
    if n == 0 and len(b) >= 8:
        n = int.from_bytes(b[4:8], 'little')
    return n


def check_idlocal(port, fan):
    """Check d. Every entry's decoded size (table size field) equals the fan's
    except IDLOCAL_SIZE_EXCEPTIONS; a compressed entry's stream header must
    agree with its table size, and an excepted entry is decoded in full.
    -> (entries compared, {entry: (fan size, port size, port stored bytes)})."""
    pt, ft = _table(port), _table(fan)
    if len(pt) != len(ft):
        raise BufCheckError('idlocal has %d entries, the fan has %d' % (len(pt), len(ft)))
    order = sorted(range(len(pt)), key=lambda k: pt[k][0])
    nxt = {k: (pt[order[j + 1]][0] if j + 1 < len(order) else len(port)) for j, k in enumerate(order)}
    changed = {}
    for i, ((po, ps), (_fo, fs)) in enumerate(zip(pt, ft)):
        psize, fsize = ps & 0x7FFFFFFF, fs & 0x7FFFFFFF
        stored = port[po:nxt[i]]
        if ps & 0x80000000 and psize:
            if _stream_size(stored) != psize:
                raise BufCheckError('idlocal entry %d: stream declares %d bytes, table says %d'
                                    % (i, _stream_size(stored), psize))
        if i in IDLOCAL_SIZE_EXCEPTIONS:
            if not ps & 0x80000000:
                raise BufCheckError('idlocal entry %d is expected to be an LZ11 stream' % i)
            got = len(_decode(stored, 'idlocal entry %d' % i))
            if got != psize:
                raise BufCheckError('idlocal entry %d decodes to %d bytes, table says %d' % (i, got, psize))
            if len(stored) >= IDLOCAL_25_STORED_MAX:
                raise BufCheckError('idlocal entry %d is stored in %d bytes, over the %d limit (literal-only '
                                    'storage?)' % (i, len(stored), IDLOCAL_25_STORED_MAX))
            changed[i] = (fsize, psize, len(stored))
            continue
        if psize != fsize:
            raise BufCheckError('idlocal entry %d decodes to %d bytes, the fan\'s to %d' % (i, psize, fsize))
        if i in IDLOCAL_STORED_BOUNDED:
            if not ps & 0x80000000:
                raise BufCheckError('idlocal entry %d is expected to be an LZ11 stream' % i)
            literal = psize + (psize + 7) // 8 + 4
            if len(stored) > literal:
                raise BufCheckError('idlocal entry %d is stored in %d bytes, over the %d of its literal-only form'
                                    % (i, len(stored), literal))
            got = len(_decode(stored, 'idlocal entry %d' % i))
            if got != psize:
                raise BufCheckError('idlocal entry %d decodes to %d bytes inside its stored bytes, table says %d'
                                    % (i, got, psize))
    return len(pt), changed


def _extents(t, total):
    """{entry: (start, end)} of every slot of a table, each ending where the next
    one in file order begins."""
    order = sorted(range(len(t)), key=lambda k: t[k][0])
    return {k: (t[k][0], t[order[j + 1]][0] if j + 1 < len(order) else total) for j, k in enumerate(order)}


def check_model_item(built, fan):
    """Check g. jpn/modelitemlocal.bin holds the bag model's textures; entry 1 (BTX0, bag_01)
    carries the redrawn plan paper. The loader sizes its buffer from the table, so the entry
    must decode to exactly the fan's size, be stored in no more bytes than the fan's, and
    still be the same BTX0; every other entry must be byte for byte the fan's.
    -> (decoded size, stored size, fan's stored size)."""
    pt, ft = _table(built), _table(fan)
    if len(pt) != len(ft):
        raise BufCheckError('modelitemlocal has %d entries, the fan has %d' % (len(pt), len(ft)))
    if MODEL_ENTRY >= len(pt):
        raise BufCheckError('modelitemlocal has no entry %d' % MODEL_ENTRY)
    pe, fe = _extents(pt, len(built)), _extents(ft, len(fan))
    for i in range(len(pt)):
        if pt[i][1] != ft[i][1]:
            raise BufCheckError('modelitemlocal entry %d: table field %#x, the fan\'s %#x' % (i, pt[i][1], ft[i][1]))
        if i != MODEL_ENTRY and built[pe[i][0]:pe[i][1]] != fan[fe[i][0]:fe[i][1]]:
            raise BufCheckError('modelitemlocal entry %d is not the fan\'s bytes' % i)
    psize = pt[MODEL_ENTRY][1] & 0x7FFFFFFF
    if not pt[MODEL_ENTRY][1] & 0x80000000:
        raise BufCheckError('modelitemlocal entry %d is expected to be an LZ11 stream' % MODEL_ENTRY)
    stored = built[pe[MODEL_ENTRY][0]:pe[MODEL_ENTRY][1]]
    fan_stored = fe[MODEL_ENTRY][1] - fe[MODEL_ENTRY][0]
    if _stream_size(stored) != psize:
        raise BufCheckError('modelitemlocal entry %d: stream declares %d bytes, table says %d'
                            % (MODEL_ENTRY, _stream_size(stored), psize))
    blob = _decode(stored, 'modelitemlocal entry %d' % MODEL_ENTRY)
    if len(blob) != psize:
        raise BufCheckError('modelitemlocal entry %d decodes to %d bytes, table says %d'
                            % (MODEL_ENTRY, len(blob), psize))
    if blob[:4] != b'BTX0' or struct.unpack_from('<I', blob, 8)[0] != psize:
        raise BufCheckError('modelitemlocal entry %d is not a BTX0 of its own size' % MODEL_ENTRY)
    if len(stored) > fan_stored:
        raise BufCheckError('modelitemlocal entry %d is stored in %d bytes, over the fan\'s %d'
                            % (MODEL_ENTRY, len(stored), fan_stored))
    return psize, len(stored), fan_stored


def check_rooms(built_idl, fan_idl, built_co, fan_co):
    """Check h. Entries ROOM_IDLOCAL of idlocal and ROOM_CUTOBJ of cutobj_local keep the
    fan's decoded size, are real LZ11 streams that decode to it, and are stored in no more
    bytes than the fan's; the other cutobj_local entries are the fan's bytes.
    -> {('idlocal', 321): (decoded, stored, fan stored), ..., ('cutobj_local', 10): ...}."""
    out = {}
    for name, built, fan, entries in (('idlocal', built_idl, fan_idl, ROOM_IDLOCAL),
                                      ('cutobj_local', built_co, fan_co, (ROOM_CUTOBJ,))):
        pt, ft = _table(built), _table(fan)
        if len(pt) != len(ft):
            raise BufCheckError('%s has %d entries, the fan has %d' % (name, len(pt), len(ft)))
        pe, fe = _extents(pt, len(built)), _extents(ft, len(fan))
        for i in entries:
            if i >= len(pt):
                raise BufCheckError('%s has no entry %d' % (name, i))
            if pt[i][1] != ft[i][1]:
                raise BufCheckError('%s entry %d: table field %#x, the fan\'s %#x' % (name, i, pt[i][1], ft[i][1]))
            size = pt[i][1] & 0x7FFFFFFF
            if not pt[i][1] & 0x80000000:
                raise BufCheckError('%s entry %d is expected to be an LZ11 stream' % (name, i))
            stored = built[pe[i][0]:pe[i][1]]
            fan_stored = fe[i][1] - fe[i][0]
            if _stream_size(stored) != size:
                raise BufCheckError('%s entry %d: stream declares %d bytes, table says %d'
                                    % (name, i, _stream_size(stored), size))
            got = len(_decode(stored, '%s entry %d' % (name, i)))
            if got != size:
                raise BufCheckError('%s entry %d decodes to %d bytes, table says %d' % (name, i, got, size))
            if len(stored) > fan_stored:
                raise BufCheckError('%s entry %d is stored in %d bytes, over the fan\'s %d'
                                    % (name, i, len(stored), fan_stored))
            out[(name, i)] = (size, len(stored), fan_stored)
        if name == 'cutobj_local':
            for i in range(len(pt)):
                if i not in CUTOBJ_CHANGED and built[pe[i][0]:pe[i][1]] != fan[fe[i][0]:fe[i][1]]:
                    raise BufCheckError('cutobj_local entry %d is not the fan\'s bytes' % i)
    return out


def check_bigg(built_idl, fan_idl, built_up, fan_up, built_co, fan_co):
    """Check k. -> {('idlocal', 328): (decoded, stored, fan stored), ...}."""
    out = {}
    for name, built, fan, entries in (('idlocal', built_idl, fan_idl, BIGG_IDLOCAL),
                                      ('upcut_local', built_up, fan_up, BIGG_UPCUT),
                                      ('cutobj_local', built_co, fan_co, (BIGG_CUTOBJ, PATCH_CUTOBJ))):
        pt, ft = _table(built), _table(fan)
        if len(pt) != len(ft):
            raise BufCheckError('%s has %d entries, the fan has %d' % (name, len(pt), len(ft)))
        pe, fe = _extents(pt, len(built)), _extents(ft, len(fan))
        for i in entries:
            if i >= len(pt):
                raise BufCheckError('%s has no entry %d' % (name, i))
            if pt[i][1] != ft[i][1]:
                raise BufCheckError('%s entry %d: table field %#x, the fan\'s %#x' % (name, i, pt[i][1], ft[i][1]))
            size = pt[i][1] & 0x7FFFFFFF
            if not pt[i][1] & 0x80000000:
                raise BufCheckError('%s entry %d is expected to be an LZ11 stream' % (name, i))
            stored = built[pe[i][0]:pe[i][1]]
            fan_stored = fe[i][1] - fe[i][0]
            if _stream_size(stored) != size:
                raise BufCheckError('%s entry %d: stream declares %d bytes, table says %d'
                                    % (name, i, _stream_size(stored), size))
            got = len(_decode(stored, '%s entry %d' % (name, i)))
            if got != size:
                raise BufCheckError('%s entry %d decodes to %d bytes, table says %d' % (name, i, got, size))
            if len(stored) > fan_stored:
                raise BufCheckError('%s entry %d is stored in %d bytes, over the fan\'s %d'
                                    % (name, i, len(stored), fan_stored))
            out[(name, i)] = (size, len(stored), fan_stored)
        if name == 'cutobj_local':
            for i in range(len(pt)):
                if i not in CUTOBJ_CHANGED and built[pe[i][0]:pe[i][1]] != fan[fe[i][0]:fe[i][1]]:
                    raise BufCheckError('cutobj_local entry %d is not the fan\'s bytes' % i)
    return out


def check_markers(built_co, fan_co):
    """Check l. -> {('cutobj_local', 2): (decoded, stored, fan stored), ...}."""
    import room_names as rn
    pt, ft = _table(built_co), _table(fan_co)
    if len(pt) != len(ft):
        raise BufCheckError('cutobj_local has %d entries, the fan has %d' % (len(pt), len(ft)))
    pe, fe = _extents(pt, len(built_co)), _extents(ft, len(fan_co))
    out = {}
    for i in MARKER_CUTOBJ:
        if i >= len(pt):
            raise BufCheckError('cutobj_local has no entry %d' % i)
        if pt[i][1] != ft[i][1]:
            raise BufCheckError('cutobj_local entry %d: table field %#x, the fan\'s %#x' % (i, pt[i][1], ft[i][1]))
        size = pt[i][1] & 0x7FFFFFFF
        if not pt[i][1] & 0x80000000:
            raise BufCheckError('cutobj_local entry %d is expected to be an LZ11 stream' % i)
        stored = built_co[pe[i][0]:pe[i][1]]
        fan_stored = fe[i][1] - fe[i][0]
        if _stream_size(stored) != size:
            raise BufCheckError('cutobj_local entry %d: stream declares %d bytes, table says %d' % (i, _stream_size(stored), size))
        dec = _decode(stored, 'cutobj_local entry %d' % i)
        if len(dec) != size:
            raise BufCheckError('cutobj_local entry %d decodes to %d bytes, table says %d' % (i, len(dec), size))
        if len(stored) > fan_stored:
            raise BufCheckError('cutobj_local entry %d is stored in %d bytes, over the fan\'s %d' % (i, len(stored), fan_stored))
        if i not in (ROOM_CUTOBJ, BIGG_CUTOBJ):
            fdec = _decode(fan_co[fe[i][0]:fe[i][1]], 'fan cutobj_local entry %d' % i)
            o = struct.unpack_from('<3I', fdec, 0)
            b = rn.Bundle(fdec[o[0]:o[1]], fdec[o[2]:])
            lo, hi = o[2] + b.tile_off, o[2] + b.tile_off + b.tile_len
            if dec[:lo] != fdec[:lo] or dec[hi:] != fdec[hi:]:
                raise BufCheckError('cutobj_local entry %d differs from the fan\'s outside its tile data' % i)
        out[('cutobj_local', i)] = (size, len(stored), fan_stored)
    for i in range(len(pt)):
        if i not in CUTOBJ_CHANGED and built_co[pe[i][0]:pe[i][1]] != fan_co[fe[i][0]:fe[i][1]]:
            raise BufCheckError('cutobj_local entry %d is not the fan\'s bytes' % i)
    return out


def check_plans(built_idl, fan_idl, built_up=None, fan_up=None):
    """Check p. The entries PLAN_IDLOCAL of idlocal and PLAN_UPCUT of upcut_local (tools/plan_labels.py)
    keep the fan's decoded size and table field, are real LZ11 streams that decode to that size, and are
    stored in no more bytes than the fan's entry (entries in PLAN_LARGER and PLAN_UP_LARGER: the slot, not the
    decodable prefix, up to the literal-only form of the decoded size plus 3 alignment bytes); the palette entry after each upcut_local plan is the fan's bytes.
    -> {('idlocal', 349): (decoded, stored, fan stored), ...}."""
    out = {}
    for name, built, fan, entries in (('idlocal', built_idl, fan_idl, PLAN_IDLOCAL),
                                      ('upcut_local', built_up, fan_up, PLAN_UPCUT)):
        if built is None:
            continue
        pt, ft = _table(built), _table(fan)
        if len(pt) != len(ft):
            raise BufCheckError('%s has %d entries, the fan has %d' % (name, len(pt), len(ft)))
        pe, fe = _extents(pt, len(built)), _extents(ft, len(fan))
        for i in entries:
            what = '%s entry %d' % (name, i)
            if i >= len(pt):
                raise BufCheckError('%s has no entry %d' % (name, i))
            if pt[i][1] != ft[i][1]:
                raise BufCheckError("%s: table field %#x, the fan's %#x" % (what, pt[i][1], ft[i][1]))
            size = pt[i][1] & 0x7FFFFFFF
            if not pt[i][1] & 0x80000000:
                raise BufCheckError('%s is expected to be an LZ11 stream' % what)
            stored = built[pe[i][0]:pe[i][1]]
            fan_stored = fe[i][1] - fe[i][0]
            if _stream_size(stored) != size:
                raise BufCheckError('%s: stream declares %d bytes, table says %d' % (what, _stream_size(stored), size))
            got = len(_decode(stored, what))
            if got != size:
                raise BufCheckError('%s decodes to %d bytes, table says %d' % (what, got, size))
            if name == 'upcut_local' and size > UPCUT_BLOCK:
                raise BufCheckError('%s decodes to %d bytes, over the %#x picture block' % (what, size, UPCUT_BLOCK))
            used = len(stored)                      # the slot: what the loader reads into its temp buffer (idlocal)
            if i in (PLAN_LARGER if name == 'idlocal' else PLAN_UP_LARGER):
                bound = size + (size + 7) // 8 + 4 + 3      # the literal-only form, as for idlocal entry 172, and up to 3 alignment bytes
            else:
                bound = fan_stored
            if used > bound:
                raise BufCheckError("%s is stored in %d bytes, over its bound %d (the fan's entry holds %d)"
                                    % (what, used, bound, fan_stored))
            if name == 'upcut_local':
                b_pal, f_pal = built[pe[i + 1][0]:pe[i + 1][1]], fan[fe[i + 1][0]:fe[i + 1][1]]
                if not pt[i + 1][1] & 0x80000000:           # a raw palette: its table size is its length, what follows is the container's 4 byte padding
                    n_pal = pt[i + 1][1] & 0x7FFFFFFF
                    ok_pal = (pt[i + 1][1] == ft[i + 1][1] and b_pal[:n_pal] == f_pal[:n_pal]
                              and not any(b_pal[n_pal:]) and not any(f_pal[n_pal:]))
                else:
                    ok_pal = b_pal == f_pal
                if not ok_pal:
                    raise BufCheckError("%s: the palette entry %d is not the fan's bytes" % (what, i + 1))
            out[(name, i)] = (size, used, fan_stored)
    return out


def check_plan_sprites(built_co, fan_co):
    """Check p (sprites). The entries PLAN_CUTOBJ of jpn/cutobj_local.bin keep the fan's table field and decoded
    size, are real LZ11 streams, are stored in no more bytes than the fan's, and differ from the fan's decoded entry
    only inside the 4bpp tile data; every cutobj_local entry outside CUTOBJ_CHANGED is the fan's bytes.
    -> {('cutobj_local', 12): (decoded, stored, fan stored)}."""
    import room_names as rn
    pt, ft = _table(built_co), _table(fan_co)
    if len(pt) != len(ft):
        raise BufCheckError('cutobj_local has %d entries, the fan has %d' % (len(pt), len(ft)))
    pe, fe = _extents(pt, len(built_co)), _extents(ft, len(fan_co))
    out = {}
    for i in PLAN_CUTOBJ:
        what = 'cutobj_local entry %d' % i
        if i >= len(pt):
            raise BufCheckError('cutobj_local has no entry %d' % i)
        if pt[i][1] != ft[i][1]:
            raise BufCheckError("%s: table field %#x, the fan's %#x" % (what, pt[i][1], ft[i][1]))
        size = pt[i][1] & 0x7FFFFFFF
        if not pt[i][1] & 0x80000000:
            raise BufCheckError('%s is expected to be an LZ11 stream' % what)
        stored = built_co[pe[i][0]:pe[i][1]]
        fan_stored = fe[i][1] - fe[i][0]
        if _stream_size(stored) != size:
            raise BufCheckError('%s: stream declares %d bytes, table says %d' % (what, _stream_size(stored), size))
        dec = _decode(stored, what)
        if len(dec) != size:
            raise BufCheckError('%s decodes to %d bytes, table says %d' % (what, len(dec), size))
        if len(stored) > fan_stored:
            raise BufCheckError("%s is stored in %d bytes, over the fan's %d" % (what, len(stored), fan_stored))
        fdec = _decode(fan_co[fe[i][0]:fe[i][1]], 'fan ' + what)
        o = struct.unpack_from('<3I', fdec, 0)
        b = rn.Bundle(fdec[o[0]:o[1]], fdec[o[2]:])
        lo, hi = o[2] + b.tile_off, o[2] + b.tile_off + b.tile_len
        if dec[:lo] != fdec[:lo] or dec[hi:] != fdec[hi:]:
            raise BufCheckError("%s differs from the fan's outside its tile data" % what)
        out[('cutobj_local', i)] = (size, len(stored), fan_stored)
    for i in range(len(pt)):
        if i not in CUTOBJ_CHANGED and built_co[pe[i][0]:pe[i][1]] != fan_co[fe[i][0]:fe[i][1]]:
            raise BufCheckError("cutobj_local entry %d is not the fan's bytes" % i)
    return out


def check_opening_card(built, fan):
    """Check i on the built and the fan's jpn/opening_local.bin bytes.
    -> (decoded size, stored size, fan's stored size) of entry 13."""
    pt, ft = _table(built), _table(fan)
    if len(pt) != len(ft):
        raise BufCheckError('opening_local has %d entries, the fan has %d' % (len(pt), len(ft)))
    if OPENING_PAL >= len(pt):
        raise BufCheckError('opening_local has no entry %d' % OPENING_PAL)
    pe, fe = _extents(pt, len(built)), _extents(ft, len(fan))

    def blob(d, t, e, i):
        raw = d[e[i][0]:e[i][1]]
        if t[i][1] & 0x80000000:
            return _decode(raw, 'opening_local entry %d' % i)
        return raw[:t[i][1] & 0x7FFFFFFF]

    for i in range(len(pt)):
        if pt[i][1] != ft[i][1]:
            raise BufCheckError('opening_local entry %d: table field %#x, the fan\'s %#x' % (i, pt[i][1], ft[i][1]))
        if i in OPENING_FREE + (OPENING_GFX, OPENING_PAL) or not ft[i][0]:
            continue
        if blob(built, pt, pe, i) != blob(fan, ft, fe, i):
            raise BufCheckError('opening_local entry %d is not the fan\'s data' % i)
    size = pt[OPENING_GFX][1] & 0x7FFFFFFF
    if not pt[OPENING_GFX][1] & 0x80000000:
        raise BufCheckError('opening_local entry %d is expected to be an LZ11 stream' % OPENING_GFX)
    stored = built[pe[OPENING_GFX][0]:pe[OPENING_GFX][1]]
    fan_stored = fe[OPENING_GFX][1] - fe[OPENING_GFX][0]
    if _stream_size(stored) != size:
        raise BufCheckError('opening_local entry %d: stream declares %d bytes, table says %d'
                            % (OPENING_GFX, _stream_size(stored), size))
    g = _decode(stored, 'opening_local entry %d' % OPENING_GFX)
    if len(g) != size:
        raise BufCheckError('opening_local entry %d decodes to %d bytes, table says %d' % (OPENING_GFX, len(g), size))
    if g[:4] != b'RGCN' or struct.unpack_from('<I', g, 8)[0] != size:
        raise BufCheckError('opening_local entry %d is not an RGCN of its own size' % OPENING_GFX)
    if len(stored) > fan_stored:
        raise BufCheckError('opening_local entry %d is stored in %d bytes, over the fan\'s %d'
                            % (OPENING_GFX, len(stored), fan_stored))
    p = blob(built, pt, pe, OPENING_PAL)
    if pt[OPENING_PAL][1] & 0x80000000 or p[:4] != b'RLCN' or len(p) != (ft[OPENING_PAL][1] & 0x7FFFFFFF):
        raise BufCheckError('opening_local entry %d is not an uncompressed RLCN of the fan\'s size' % OPENING_PAL)
    return size, len(stored), fan_stored


def check_cutdata(cd):
    """Check e. -> (records, decoded size) of slot 47."""
    t = _table(cd)
    if CUT_SLOT >= len(t):
        raise BufCheckError('cutdata has %d slots, no slot %d' % (len(t), CUT_SLOT))
    o, s = t[CUT_SLOT]
    dsize = s & 0x7FFFFFFF
    live = sorted(q for q, _z in t if q > o)
    raw = cd[o:live[0] if live else len(cd)]
    blob = _decode(raw, 'cutdata slot %d' % CUT_SLOT) if s & 0x80000000 else raw[:dsize]
    if len(blob) != dsize:
        raise BufCheckError('cutdata slot %d decodes to %d bytes, table says %d' % (CUT_SLOT, len(blob), dsize))
    if len(blob) < 6:
        raise BufCheckError('cutdata slot %d is %d bytes, too short for a header' % (CUT_SLOT, len(blob)))
    records = struct.unpack_from('<H', blob, 4)[0]
    if records > CUT_MAX_RECORDS:
        raise BufCheckError('cutdata slot %d has %d records, over the %d-entry array'
                            % (CUT_SLOT, records, CUT_MAX_RECORDS))
    if dsize > CUT_MAX_DSIZE:
        raise BufCheckError('cutdata slot %d decodes to %d bytes, over the %d the fan\'s largest slot has'
                            % (CUT_SLOT, dsize, CUT_MAX_DSIZE))
    return records, dsize


def check_commence(blob25):
    """Check z. The Mind Chess start banner's "Commence" flies in as two halves (cells 7 and 8 of idlocal 25, tile
    fields 112, 192 and 128, 208): where they meet (the last column of field 192, the first of field 128) there
    may be outline (index 11) but no letter fill, or the cut goes through a letter while they travel."""
    start = struct.unpack_from('<I', blob25, 8)[0]
    rgcn = blob25[start:]
    char = rgcn.find(b'RAHC')
    mapping = struct.unpack_from('<I', blob25[struct.unpack_from('<I', blob25, 0)[0] + 24:], 8)[0]
    unit = 32 * (1 << (mapping & 3))
    data = char + 8 + struct.unpack_from('<I', rgcn, char + 8 + 20)[0]
    cut = 0
    if char < 0 or data + 192 * unit + 64 * 32 > len(rgcn):
        raise BufCheckError('idlocal 25 has no tiles for the two halves of "Commence" (not the banner the build writes)')
    for field, col in ((192, 63), (128, 0)):
        inked = 0
        for ty in range(8):
            tile = data + field * unit + (ty * 8 + col // 8) * 32
            for y in range(8):
                byte = rgcn[tile + y * 4 + (col % 8) // 2]
                v = byte >> 4 if col % 2 else byte & 15
                inked += v != 0
                if v not in (0, 11):
                    cut += 1
        if not inked:
            raise BufCheckError('idlocal 25: column %d of field %d is empty, so the two halves of "Commence" do '
                                'not meet' % (col, field))
    if cut:
        raise BufCheckError('idlocal 25: %d pixels of letter fill lie on the cut between the two halves of '
                            '"Commence" (the cut goes through a letter)' % cut)


def check_blobs(spt, idlocal, cutdata, fan_idlocal):
    """Run checks a-e on the three built files (bytes) and the fan's idlocal.
    Returns the one-line summary; raises BufCheckError on the first failure."""
    entries = spt_entries(spt)
    a_entry, a_need, exempt, n_spt = check_spt_need(entries)
    b_max, b_where, n_boxes, l_max, l_where = check_boxes(entries)
    c_max, c_where = check_exam_rows(entries)
    t_cards, t_bad = check_card_boxes(entries)
    n_id, changed = check_idlocal(idlocal, fan_idlocal)
    o25, _s25 = _table(idlocal)[25]
    check_commence(_decode(idlocal[o25:], 'idlocal entry 25'))
    e_rec, e_size = check_cutdata(cutdata)
    ex = ', '.join('%d at %#x' % kv for kv in sorted(exempt.items())) or 'none'
    ch = ', '.join('%d %d->%d bytes (stored %d)' % ((k,) + v) for k, v in sorted(changed.items())) or 'none'
    return ('buffer checks passed: (a) spt need max %#x of %#x at entry %d over %d entries (exempt: %s); '
            '(b) text box max %d of %d units at entry %d row %d over %d non-empty boxes '
            '(loose text runs, reported not limited: max %d at entry %d row %d); '
            '(c) exam rows max %d of %d plain units at entry %d row %d; '
            '(d) idlocal %d entries same size as the fan except %s; '
            '(e) cutdata slot %d has %d of %d records, %d of %d bytes; (z) "Commence" cut between letters; '
            '(t) %d {E101}<FFFF> card boxes, %d closed straight away by {E102}'
            % (a_need, SPT_LIMIT, a_entry, n_spt, ex,
               b_max, BOX_LIMIT, b_where[0], b_where[1], n_boxes, l_max, l_where[0], l_where[1],
               c_max, EXAM_ROW_LIMIT, c_where[0], c_where[1],
               n_id, ch,
               CUT_SLOT, e_rec, CUT_MAX_RECORDS, e_size, CUT_MAX_DSIZE, t_cards, t_bad))


def check_logic_cards(built, fan):
    """Check f on the built and the fan's jpn/logic_keyword_local.bin bytes.
    Returns (cards checked, {entry: (declared, extent)} for cards whose OBJs pass the declared
    data); raises BufCheckError."""
    import logic_cards as L
    from nitro import ncgr
    from ncer import ncer
    B, F = L.table(built), L.table(fan)
    if len(B) != len(F):
        raise BufCheckError('logic_keyword_local.bin has %d entries, the fan has %d' % (len(B), len(F)))
    n, past = 0, {}
    for e, sub in enumerate(B):
        if sub[:4] != L.SUB_MAGIC:
            continue
        parts = L.sub_split(sub)
        gfx = next((p for p in parts if p[:4] == b'RGCN'), None)
        rec = next((p for p in parts if p[:4] == b'RECN'), None)
        cells = ncer(rec)[0] if rec else []
        objs = next((c for c in cells if c), None)
        if gfx is None or objs is None:
            continue
        n += 1
        tiles, bpp = ncgr(gfx)[:2]
        need = L.obj_extent(objs, bpp)
        start = 0x18 + struct.unpack_from('<I', gfx, 0x18 + 20)[0]
        held = len(gfx) - start
        if need > held:
            raise BufCheckError('logic card %d: its OBJs reach tile byte %d but the RGCN part holds only %d'
                                % (e, need, held))
        if need <= len(tiles):
            continue
        past[e] = (len(tiles), need)
        if sub == F[e]:
            continue    # the fan card kept whole: its tail is the end of its own phrase
        if F[e][:4] != L.SUB_MAGIC:
            raise BufCheckError('logic card %d has no fan card to compare its tail with' % e)
        fg = next(p for p in L.sub_split(F[e]) if p[:4] == b'RGCN')
        fs = 0x18 + struct.unpack_from('<I', fg, 0x18 + 20)[0]
        fan_tail = fg[fs + len(tiles):fs + need]
        if any(fan_tail) and gfx[start + len(tiles):start + need] == fan_tail:
            raise BufCheckError('logic card %d: bytes %d..%d, past the declared data but inside its OBJs, '
                                'are still the fan tail' % (e, len(tiles), need))
    check_logic_sizes(built, fan)
    return n, past


def _lz11_literal_bound(n):
    """Stored bytes of n decoded bytes in literal-only LZ11 (4 header, one flag byte per 8 bytes), 4-aligned."""
    return (4 + n + (n + 7) // 8 + 3) // 4 * 4


def check_logic_sizes(built, fan):
    """Every logic_keyword_local.bin card that differs from the fan's decodes to the fan's size,
    says so in the table and in its LZ11 header, and is stored in no more than the literal-only
    form needs. Raises BufCheckError; returns the number of rewritten cards."""
    import logic_cards as L
    pt, ft = _table(built), _table(fan)
    if len(pt) != len(ft):
        raise BufCheckError('logic_keyword_local.bin has %d entries, the fan has %d' % (len(pt), len(ft)))
    B, F = L.table(built), L.table(fan)
    ext = _extents(pt, len(built))
    n = 0
    for e in range(len(pt)):
        if B[e] == F[e]:
            continue
        n += 1
        if len(B[e]) != len(F[e]):
            raise BufCheckError('logic card %d decodes to %d bytes, the fan card to %d' % (e, len(B[e]), len(F[e])))
        if (pt[e][1] & 0x80000000) != (ft[e][1] & 0x80000000):
            raise BufCheckError('logic card %d is stored %s, the fan card %s'
                                % (e, 'compressed' if pt[e][1] & 0x80000000 else 'raw',
                                   'compressed' if ft[e][1] & 0x80000000 else 'raw'))
        if pt[e][1] & 0x7FFFFFFF != len(F[e]):
            raise BufCheckError('logic card %d: table size field %d, the fan card decodes to %d'
                                % (e, pt[e][1] & 0x7FFFFFFF, len(F[e])))
        stored = built[ext[e][0]:ext[e][1]]
        if pt[e][1] & 0x80000000 and _stream_size(stored) != len(F[e]):
            raise BufCheckError('logic card %d: LZ11 header declares %d bytes, the fan card decodes to %d'
                                % (e, _stream_size(stored), len(F[e])))
        if len(stored) > _lz11_literal_bound(len(F[e])):
            raise BufCheckError('logic card %d is stored in %d bytes, over the %d the literal-only form needs'
                                % (e, len(stored), _lz11_literal_bound(len(F[e]))))
    return n


def check_logic_names(built, fan):
    """The six keyword slots whose description differs from Capcom's by a comma must have both
    cards rewritten (not the fan's drawings). Raises BufCheckError."""
    import logic_cards as L
    B, F = L.table(built), L.table(fan)
    for e in LOGIC_PUNCT_ENTRIES:
        if B[e] == F[e]:
            raise BufCheckError("logic card %d still has the fan drawing; slot %d should carry Capcom's name"
                                % (e, e - 1 if e < 135 else e - 135))
    return len(LOGIC_PUNCT_ENTRIES)


def _stream_len(st, size, what):
    """Bytes of `st` an LZ11 stream actually uses to decode `size` bytes (smallest prefix that decodes)."""
    lo, hi = 4, len(st)
    try:
        ok = len(lz11.decompress(st)) == size
    except (IndexError, ValueError):
        ok = False
    if not ok:
        raise BufCheckError('%s: the LZ11 stream does not decode to %d bytes inside its %d stored bytes'
                            % (what, size, len(st)))
    while lo < hi:
        mid = (lo + hi) // 2
        try:
            good = len(lz11.decompress(st[:mid])) == size
        except (IndexError, ValueError):
            good = False
        if good:
            hi = mid
        else:
            lo = mid + 1
    return lo


def _tile_span(dec, what):
    """(start, end) of the RGCN tile data inside a decoded icon entry (a sprite bundle of three offsets)
    or a bare RGCN picture (jpn/upcut_local.bin)."""
    if len(dec) < 0x20:
        raise BufCheckError('%s is %d bytes, too short for an icon' % (what, len(dec)))
    g = 0 if dec[:4] == b'RGCN' else struct.unpack_from('<3I', dec, 0)[2]
    if dec[g:g + 4] != b'RGCN':
        raise BufCheckError('%s has no RGCN part at %#x' % (what, g))
    body = g + 16 + 8
    dsize, doff = struct.unpack_from('<II', dec, body + 16)
    return body + doff, body + doff + dsize


def check_idcom_icons(built, fan, entries=None, name='idcom.bin'):
    """Check j on the built and the fan's com/idcom.bin bytes (or, with `entries` and name, another container
    whose icons are written in place the same way: com/logic_keyword.bin).
    -> {icon entry: (decoded size, stream bytes used, fan's stored bytes)}."""
    entries = ICON_ENTRIES if entries is None else entries
    import numpy as np
    import choice_strips as cs
    t = _table(fan)
    ext = _extents(t, len(fan))
    relaid = len(built) != len(fan)
    if relaid:
        # com/idcom.bin laid out again because an icon is stored larger (IDCOM_GROW): the table keeps its slot count, its
        # sizes and its terminator, the data starts right after it, offsets ascend, and every entry that is not an icon
        # is the fan's bytes, moved
        if name != 'idcom.bin':
            raise BufCheckError('%s is %d bytes, the fan\'s %d (the icons are written in place)' % (name, len(built), len(fan)))
        bt = _table(built)
        if len(bt) != len(t):
            raise BufCheckError('%s has %d table slots, the fan\'s %d' % (name, len(bt), len(t)))
        if struct.unpack_from('<I', built, 0)[0] != 8 * len(bt):
            raise BufCheckError('%s: the first offset is not the table length' % name)
        if bt[-1] != (len(built), 0):
            raise BufCheckError('%s: the last slot is %r, expected (file length %d, 0)' % (name, bt[-1], len(built)))
        for ge, cap in sorted(IDCOM_GROW.items()):
            # the cap of the block the column +8 icons are read into, tested on the built table alone (not through the
            # comparison with the fan's size field below, which would make it unreachable)
            if bt[ge][1] & 0x7FFFFFFF > cap:
                raise BufCheckError('%s entry %d: the table says %d decoded bytes, over the %d the column +8 icon block holds'
                                    % (name, ge, bt[ge][1] & 0x7FFFFFFF, cap))
        if [s_ for _o, s_ in bt] != [s_ for _o, s_ in t]:
            raise BufCheckError('%s: a table size field differs from the fan\'s' % name)
        offs = [o for o, _s in bt if o]
        if len(set(offs)) != len({o for o, _s in t if o}):
            raise BufCheckError('%s: the offsets are not the fan\'s set of distinct places' % name)
        if sorted(range(len(bt)), key=lambda i: (t[i][0], i)) != sorted(range(len(bt)), key=lambda i: (bt[i][0], i)):
            raise BufCheckError('%s: the entries are not in the fan\'s order' % name)
        for i in range(len(bt)):
            if t[i][0] and (bt[i][0] - t[i][0]) % 4:
                raise BufCheckError('%s entry %d: the offset moved by %d bytes, not a multiple of four (its alignment would change)'
                                    % (name, i, bt[i][0] - t[i][0]))
        bext = _extents(bt, len(built))
    else:
        if built[:struct.unpack_from('<I', fan, 0)[0]] != fan[:struct.unpack_from('<I', fan, 0)[0]]:
            raise BufCheckError('%s table differs from the fan\'s' % name)
        bext = ext
    touched = set(entries) | set(entries.values())
    if name == 'idcom.bin':
        touched |= set(NURSE_ENTRIES['com/idcom.bin'])          # the nurse's portrait icons (check q)
    for i in range(len(t)):
        a, b = ext[i]
        ba, bb = bext[i]
        if i not in touched and built[ba:bb] != fan[a:b]:
            raise BufCheckError('%s entry %d is not the fan\'s bytes' % (name, i))
    out = {}
    for e, pe in sorted(entries.items()):
        what = '%s entry %d' % (name, e)
        a, b = ext[e]
        ba, bb = bext[e]
        if not t[e][1] & 0x80000000:
            raise BufCheckError('%s is expected to be an LZ11 stream' % what)
        size = t[e][1] & 0x7FFFFFFF
        st, fst = built[ba:bb], fan[a:b]
        if _stream_size(st) != size:
            raise BufCheckError('%s: stream declares %d bytes, table says %d' % (what, _stream_size(st), size))
        used = _stream_len(st, size, what)
        dec = lz11.decompress(st)
        fdec = lz11.decompress(fst)
        if len(dec) != len(fdec):
            raise BufCheckError('%s decodes to %d bytes, the fan\'s to %d' % (what, len(dec), len(fdec)))
        if used > len(fst):
            if not (relaid and name == 'idcom.bin' and e in IDCOM_GROW):
                raise BufCheckError('%s is stored in %d bytes, over the fan\'s %d' % (what, used, len(fst)))
            if len(dec) > IDCOM_GROW[e]:
                raise BufCheckError('%s decodes to %d bytes, over the %d the column +8 icon block holds'
                                    % (what, len(dec), IDCOM_GROW[e]))
        s0, s1 = _tile_span(dec, what)
        if (s0, s1) != _tile_span(fdec, what):
            raise BufCheckError('%s: the tile data moved' % what)
        if dec[:s0] != fdec[:s0] or dec[s1:] != fdec[s1:]:
            raise BufCheckError('%s differs from the fan\'s outside its tile data' % what)
        if (np.array(cs.grid(dec), np.uint8) == 0).any():
            raise BufCheckError('%s draws index 0, the transparent key' % what)
        pa, pb = ext[pe]
        qa, qb = bext[pe]
        pw, pf = built[qa:qb], fan[pa:pb]
        if len(pw) != 90 or pw[:4] != b'RLCN':
            raise BufCheckError('%s palette entry %d is not the fan\'s 90-byte RLCN' % (name, pe))
        ttlp = pf.find(b'TTLP')
        c0 = ttlp + 8 + 16
        if pw[:c0 + 2] != pf[:c0 + 2] or pw[c0 + 32:] != pf[c0 + 32:]:
            raise BufCheckError('%s palette entry %d differs from the fan\'s outside colours 1-15' % (name, pe))
        out[e] = (len(dec), used, len(fst))
    return out


def check_plates(built, fan):
    """Check k on the built and the fan's jpn/idlocal.bin bytes.
    -> {entry: (decoded size, stored extent, fan's extent)} for the redrawn plates."""
    from plates import PLATES
    from nitro import ncgr
    pt, ft = _table(built), _table(fan)
    if len(pt) != len(ft):
        raise BufCheckError('idlocal has %d entries, the fan has %d' % (len(pt), len(ft)))
    pe, fe = _extents(pt, len(built)), _extents(ft, len(fan))
    out = {}
    for i in range(PLATE_FIRST, PLATE_LAST + 1):
        what = 'nameplate %d' % i
        stored, fstored = built[pe[i][0]:pe[i][1]], fan[fe[i][0]:fe[i][1]]
        if i not in PLATES:
            if stored != fstored:
                raise BufCheckError("%s is not the fan's bytes (only plates.PLATES may change)" % what)
            continue
        if pt[i][1] != ft[i][1]:
            raise BufCheckError("%s: table field %#x, the fan's %#x" % (what, pt[i][1], ft[i][1]))
        size = pt[i][1] & 0x7FFFFFFF
        if not pt[i][1] & 0x80000000:
            raise BufCheckError('%s is expected to be an LZ11 stream' % what)
        if _stream_size(stored) != size:
            raise BufCheckError('%s: stream declares %d bytes, table says %d' % (what, _stream_size(stored), size))
        _stream_len(stored, size, what)
        dec, fdec = lz11.decompress(stored), lz11.decompress(fstored)
        if len(dec) != len(fdec):
            raise BufCheckError("%s decodes to %d bytes, the fan's to %d" % (what, len(dec), len(fdec)))
        tiles = ncgr(fdec)[0]
        pos = fdec.find(tiles)
        if pos <= 0 or dec[:pos] != fdec[:pos] or dec[pos + len(tiles):] != fdec[pos + len(tiles):]:
            raise BufCheckError("%s differs from the fan's outside its tile data" % what)
        extent, fextent = pe[i][1] - pe[i][0], fe[i][1] - fe[i][0]
        limit = PLATE_STORED_OVER.get(i, fextent)
        if limit < fextent or limit > _lz11_literal_bound(size):
            raise BufCheckError("%s: PLATE_STORED_OVER allows %d, outside the fan's %d .. literal-only %d"
                                % (what, limit, fextent, _lz11_literal_bound(size)))
        if extent > limit:
            raise BufCheckError("%s is stored in %d bytes, over its %d (the fan's slot is %d)" % (what, extent, limit, fextent))
        out[i] = (len(dec), extent, fextent)
    if set(out) != set(PLATES):
        raise BufCheckError('nameplates checked %s, expected %s' % (sorted(out), sorted(PLATES)))
    return out


def check_item_pics(built_up, fan_up):
    """Check m. The item pictures tools/item_pics.py re-letters in jpn/upcut_local.bin (ITEM_UPCUT, each with its
    palette in the next entry). Each must keep the fan's table field (decoded size, compressed flag), be a real
    LZ11 stream that declares and decodes to exactly that size, be stored in no more bytes than the fan's entry
    (ITEM_UPCUT_BIG, the pictures of tools/cg_names.py, are exempt from that one rule),
    keep the fan's palette entry byte for byte (NEWS_ENTRY: outside NEWS_PAL_SLOTS), and differ from the fan's picture only inside its tile data.
    -> {entry: (decoded size, stream bytes used, fan's stored bytes)}."""
    pt, ft = _table(built_up), _table(fan_up)
    if len(pt) != len(ft):
        raise BufCheckError('upcut_local has %d entries, the fan has %d' % (len(pt), len(ft)))
    pe, fe = _extents(pt, len(built_up)), _extents(ft, len(fan_up))
    out = {}
    for e in ITEM_UPCUT + ITEM_UPCUT_BIG:
        what = 'upcut_local entry %d' % e
        if pt[e][1] & 0x7FFFFFFF > UPCUT_FIXED_CAP:
            raise BufCheckError('%s: the table says %d decoded bytes, over the %d picture buffer'
                                % (what, pt[e][1] & 0x7FFFFFFF, UPCUT_FIXED_CAP))
        if pt[e][1] != ft[e][1]:
            raise BufCheckError('%s: table field %#x, the fan\'s %#x' % (what, pt[e][1], ft[e][1]))
        size = pt[e][1] & 0x7FFFFFFF
        if not pt[e][1] & 0x80000000:
            raise BufCheckError('%s is expected to be an LZ11 stream' % what)
        stored = built_up[pe[e][0]:pe[e][1]]
        fstored = fan_up[fe[e][0]:fe[e][1]]
        if _stream_size(stored) != size:
            raise BufCheckError('%s: stream declares %d bytes, table says %d' % (what, _stream_size(stored), size))
        used = _stream_len(stored, size, what)
        dec, fdec = lz11.decompress(stored), lz11.decompress(fstored)
        if len(dec) != len(fdec):
            raise BufCheckError('%s decodes to %d bytes, the fan\'s to %d' % (what, len(dec), len(fdec)))
        if used > len(fstored) and e not in ITEM_UPCUT_BIG:
            raise BufCheckError('%s is stored in %d bytes, over the fan\'s %d' % (what, used, len(fstored)))
        s0, s1 = _tile_span(dec, what)
        if (s0, s1) != _tile_span(fdec, what):
            raise BufCheckError('%s: the tile data moved' % what)
        if dec[:s0] != fdec[:s0] or dec[s1:] != fdec[s1:]:
            raise BufCheckError('%s differs from the fan\'s outside its tile data' % what)
        if pt[e + 1][1] != ft[e + 1][1]:
            raise BufCheckError('upcut_local entry %d: table field %#x, the fan\'s %#x' % (e + 1, pt[e + 1][1], ft[e + 1][1]))
        pal = built_up[pe[e + 1][0]:pe[e + 1][1]]
        fpal = fan_up[fe[e + 1][0]:fe[e + 1][1]]
        if pt[e + 1][1] & 0x80000000:
            pal, fpal = lz11.decompress(pal), lz11.decompress(fpal)
        else:
            pal, fpal = pal[:pt[e + 1][1]], fpal[:ft[e + 1][1]]
        if e == NEWS_ENTRY and len(pal) == len(fpal):
            c0 = pal.find(b'TTLP') + 24                     # the headline's own colours (tools/art_touch.py), nothing else
            if {(k - c0) // 2 for k in range(len(pal)) if pal[k] != fpal[k]} - set(NEWS_PAL_SLOTS):
                raise BufCheckError('upcut_local palette entry %d changes colours outside the news headline\'s' % (e + 1))
        elif pal != fpal:
            raise BufCheckError('upcut_local palette entry %d is not the fan\'s bytes' % (e + 1))
        out[e] = (size, used, len(fstored))
    return out


def check_menu_button(built_idl, fan_idl):
    """Check n. The partner card's button text (tools/menu_button.py): jpn/idlocal.bin entry 357 (the card's tiles) keeps the
    fan's table field, is a real LZ11 stream that declares and decodes to that size, is stored in no more bytes than the fan's
    entry and differs from it only in its tile data; the cells (356) and the palette (358) are the fan's bytes.
    -> (decoded size, stream bytes used, fan's stored bytes)."""
    pt, ft = _table(built_idl), _table(fan_idl)
    if len(pt) != len(ft):
        raise BufCheckError('idlocal has %d entries, the fan has %d' % (len(pt), len(ft)))
    pe, fe = _extents(pt, len(built_idl)), _extents(ft, len(fan_idl))
    e = MENU_TILES
    if pt[e][1] != ft[e][1]:
        raise BufCheckError('idlocal entry %d: table field %#x, the fan\'s %#x' % (e, pt[e][1], ft[e][1]))
    size = pt[e][1] & 0x7FFFFFFF
    if not pt[e][1] & 0x80000000:
        raise BufCheckError('idlocal entry %d is expected to be an LZ11 stream' % e)
    stored, fstored = built_idl[pe[e][0]:pe[e][1]], fan_idl[fe[e][0]:fe[e][1]]
    if _stream_size(stored) != size:
        raise BufCheckError('idlocal entry %d: stream declares %d bytes, table says %d' % (e, _stream_size(stored), size))
    used = _stream_len(stored, size, 'idlocal entry %d' % e)
    dec, fdec = lz11.decompress(stored), lz11.decompress(fstored)
    if len(dec) != len(fdec):
        raise BufCheckError('idlocal entry %d decodes to %d bytes, the fan\'s to %d' % (e, len(dec), len(fdec)))
    if used > len(fstored):
        raise BufCheckError('idlocal entry %d is stored in %d bytes, over the fan\'s %d' % (e, used, len(fstored)))
    s0, s1 = _tile_span(dec, 'idlocal entry %d' % e)
    if (s0, s1) != _tile_span(fdec, 'fan idlocal entry %d' % e):
        raise BufCheckError('idlocal entry %d: the tile data moved' % e)
    if dec[:s0] != fdec[:s0] or dec[s1:] != fdec[s1:]:
        raise BufCheckError('idlocal entry %d differs from the fan\'s outside its tile data' % e)
    for o in MENU_OTHERS:
        if pt[o][1] != ft[o][1]:
            raise BufCheckError('idlocal entry %d: table field %#x, the fan\'s %#x' % (o, pt[o][1], ft[o][1]))
        a, b = built_idl[pe[o][0]:pe[o][1]], fan_idl[fe[o][0]:fe[o][1]]
        if pt[o][1] & 0x80000000:
            a, b = lz11.decompress(a), lz11.decompress(b)
        else:
            a, b = a[:pt[o][1]], b[:ft[o][1]]
        if a != b:
            raise BufCheckError('idlocal entry %d is not the fan\'s bytes' % o)
    return size, used, len(fstored)


def check_nurse(cont, built, fan):
    """Check q on one container. -> {entry: (decoded size, stream bytes used, fan's stored bytes)}."""
    entries = NURSE_ENTRIES[cont]
    t = _table(fan)
    ext = _extents(t, len(fan))
    if cont == 'com/idcom.bin':
        # the item icons may lay this file out again (check j proves that layout, and that every entry apart from
        # the icons it lists and these two is the fan's bytes): read the nurse's entries through the built table
        bt = _table(built)
        if len(bt) != len(t):
            raise BufCheckError('%s has %d table slots, the fan\'s %d' % (cont, len(bt), len(t)))
        bext = _extents(bt, len(built))
        for e in sorted(entries):
            if bt[e][1] != t[e][1]:
                raise BufCheckError('%s entry %d: table field %#x, the fan\'s %#x' % (cont, e, bt[e][1], t[e][1]))
            if bext[e][1] - bext[e][0] != ext[e][1] - ext[e][0]:
                raise BufCheckError('%s entry %d slot is %d bytes, the fan\'s %d'
                                    % (cont, e, bext[e][1] - bext[e][0], ext[e][1] - ext[e][0]))
    else:
        if len(built) != len(fan):
            raise BufCheckError('%s is %d bytes, the fan\'s %d (the nurse\'s cap is written in place)'
                                % (cont, len(built), len(fan)))
        tlen = struct.unpack_from('<I', fan, 0)[0]
        if built[:tlen] != fan[:tlen]:
            raise BufCheckError('%s table differs from the fan\'s' % cont)
        bext = ext
        for i in range(len(t)):
            a, b = ext[i]
            if i not in entries and built[a:b] != fan[a:b]:
                raise BufCheckError('%s entry %d is not the fan\'s bytes' % (cont, i))
    out = {}
    for e in sorted(entries):
        what = '%s entry %d' % (cont, e)
        a, b = ext[e]
        if not t[e][1] & 0x80000000:
            raise BufCheckError('%s is expected to be an LZ11 stream' % what)
        size = t[e][1] & 0x7FFFFFFF
        st, fst = built[bext[e][0]:bext[e][1]], fan[a:b]
        if _stream_size(st) != size:
            raise BufCheckError('%s: stream declares %d bytes, table says %d' % (what, _stream_size(st), size))
        used = _stream_len(st, size, what)
        dec, fdec = _decode(st, what), _decode(fst, what + ' (fan)')
        if len(dec) != len(fdec):
            raise BufCheckError('%s decodes to %d bytes, the fan\'s to %d' % (what, len(dec), len(fdec)))
        # (no 'used > len(fst)' test: the stream is read from a slot of exactly the fan's size, in place
        # or checked above, so used <= len(st) == len(fst) always; the real bound is that the stream
        # decodes to the table's size inside that slot, which _stream_len raises on)
        s0, s1 = _tile_span(dec, what)
        if (s0, s1) != _tile_span(fdec, what + ' (fan)'):
            raise BufCheckError('%s: the tile data moved' % what)
        if dec[:s0] != fdec[:s0] or dec[s1:] != fdec[s1:]:
            raise BufCheckError('%s differs from the fan\'s outside its tile data' % what)
        if cont == 'com/idcom.bin':
            # 4 bpp: a nibble the fan drew must not become 0
            for k in range(s0, s1):
                for sh in (0, 4):
                    if (fdec[k] >> sh) & 15 and not (dec[k] >> sh) & 15:
                        raise BufCheckError('%s: a drawn pixel became index 0 (the transparent key)' % what)
        else:
            for k in range(s0, s1):
                if fdec[k] and not dec[k]:
                    raise BufCheckError('%s: a drawn pixel became index 0 (the transparent key)' % what)
        out[e] = (len(dec), used, len(fst))
    return out


def _rgcn_pixels(dec, what):
    """(start, end) of the pixel data of a raw RGCN picture."""
    if dec[:4] != b'RGCN' or dec[16:20] != b'RAHC':
        raise BufCheckError('%s is not an RGCN picture' % what)
    body = 24
    dsize, doff = struct.unpack_from('<II', dec, body + 16)
    if body + doff + dsize > len(dec):
        raise BufCheckError('%s: RGCN data runs past the entry' % what)
    return body + doff, body + doff + dsize


def check_signs(cont, built, fan):
    """Check s on one container. -> {entry: (decoded size, stream bytes used, fan's stored bytes)}."""
    entries = SIGN_ENTRIES[cont]
    t = _table(fan)
    ext = _extents(t, len(fan))
    if cont in SIGN_REBUILT:
        bt = _table(built)
        bext = _extents(bt, len(built))
        if len(bt) != len(t):
            raise BufCheckError('%s has %d entries, the fan\'s %d' % (cont, len(bt), len(t)))
        for e in sorted(entries):
            if bt[e][1] != t[e][1]:
                raise BufCheckError('%s entry %d table field %#x, the fan\'s %#x' % (cont, e, bt[e][1], t[e][1]))
            if bext[e][1] - bext[e][0] != ext[e][1] - ext[e][0]:
                raise BufCheckError('%s entry %d slot is %d bytes, the fan\'s %d'
                                    % (cont, e, bext[e][1] - bext[e][0], ext[e][1] - ext[e][0]))
    else:
        bext = ext
        if len(built) != len(fan):
            raise BufCheckError('%s is %d bytes, the fan\'s %d (the pictures are written in place)'
                                % (cont, len(built), len(fan)))
        tlen = struct.unpack_from('<I', fan, 0)[0]
        if built[:tlen] != fan[:tlen]:
            raise BufCheckError('%s table differs from the fan\'s' % cont)
        for i in range(len(t)):
            a, b = ext[i]
            if i not in entries and built[a:b] != fan[a:b]:
                raise BufCheckError('%s entry %d is not the fan\'s bytes' % (cont, i))
    out = {}
    for e in sorted(entries):
        what = '%s entry %d' % (cont, e)
        a, b = ext[e]
        if not t[e][1] & 0x80000000:
            raise BufCheckError('%s is expected to be an LZ11 stream' % what)
        size = t[e][1] & 0x7FFFFFFF
        st, fst = built[bext[e][0]:bext[e][1]], fan[a:b]
        if _stream_size(st) != size:
            raise BufCheckError('%s: stream declares %d bytes, table says %d' % (what, _stream_size(st), size))
        used = _stream_len(st, size, what)
        dec, fdec = _decode(st, what), _decode(fst, what + ' (fan)')
        if len(dec) != len(fdec):
            raise BufCheckError('%s decodes to %d bytes, the fan\'s to %d' % (what, len(dec), len(fdec)))
        # (no 'used > len(fst)' test: the stream is read from a slot of exactly the fan's size, in place
        # or checked above, so used <= len(st) == len(fst) always; the real bound is that the stream
        # decodes to the table's size inside that slot, which _stream_len raises on)
        s0, s1 = _rgcn_pixels(dec, what)
        if (s0, s1) != _rgcn_pixels(fdec, what + ' (fan)'):
            raise BufCheckError('%s: the pixel data moved' % what)
        if dec[:s0] != fdec[:s0] or dec[s1:] != fdec[s1:]:
            raise BufCheckError('%s differs from the fan\'s outside its pixel data' % what)
        out[e] = (len(dec), used, len(fst))
    return out


def rom_file(rom, path):
    """One file's bytes out of a ROM image."""
    from inject import file_id
    fid = file_id(rom, path)
    if fid is None:
        raise BufCheckError('%s is not in the ROM' % path)
    fat = struct.unpack_from('<I', rom, 0x48)[0]
    a, b = struct.unpack_from('<II', rom, fat + fid * 8)
    return bytes(rom[a:b])


def rom_files(rom):
    """The three files out of a ROM image: (spt, idlocal, cutdata) bytes."""
    return tuple(rom_file(rom, p) for p in ('jpn/spt.bin', 'jpn/idlocal.bin', 'com/cutdata.bin'))


DESC_ENTRIES = (395, 432)
DESC_LINES, DESC_LINE_LIMIT = 4, 63
# containers with a u32 offset, u32 size table that the port rewrites entry by entry (spt and cutdata: checks u and w)
SWEEP = ('com/bustup.bin', 'com/idcom.bin', 'com/logic_keyword.bin', 'com/logicbg.bin', 'com/mapbg.bin', 'com/upcut.bin',
         'jpn/cutobj_local.bin', 'jpn/idlocal.bin', 'jpn/logic_keyword_local.bin', 'jpn/modelitemlocal.bin',
         'jpn/opening_local.bin', 'jpn/save_local.bin', 'jpn/title_local.bin', 'jpn/upcut_local.bin')
REWRITTEN = SWEEP + ('jpn/spt.bin', 'com/cutdata.bin', 'com/kenji2_sound.sdat')
SWEEP_SIZE = {('jpn/idlocal.bin', 25): 40052}       # the Mind Chess banner, 768 -> 896 tiles
IDLOCAL_25_HEADERS = '52b9fe1f95211f77d19245cea04918383f269c61ec5a753dbfa40796aed9c16b'
GRAPHIC_MAGIC = (b'RGCN', b'RLCN', b'RCSN', b'RECN', b'RNAN', b'BTX0')
ZERO_RUN_SHARE = 0.35        # measured on 1.11.6: at most 0.17 outside upcut_local; half a stream zeroed gives 0.5
BANNER_ICON_SHA256 = 'e8a76a535365835f9220b8b013da8f004fd530765af1eb2636e445104ec47def'
# every entry of the SWEEP containers that some step redraws (measured: those that differ from the fan's in 1.11.6 or
# after it). Every other entry must be the fan's. A step that starts to draw another entry has to add it here.
REDRAWN = {k: {n for r in v.split() for n in range(int(r.split('-')[0]), int(r.split('-')[-1]) + 1)} for k, v in {
    'com/bustup.bin':
        '252-255 264',
    'com/idcom.bin':
        '137 280-281 327 403 405 451 453 479 481 483 485 487 489 519 539 541 547 549 555 557 563 572-575 '
        '735 737 951 953',
    'com/logic_keyword.bin':
        '82 92 192',
    'com/logicbg.bin':
        '14 34',
    'com/mapbg.bin':
        '10 20 22 30 54 56 60',
    'com/upcut.bin':
        '128 318 388 392 400 406 408',
    'jpn/cutobj_local.bin':
        '2 4 6 8 10 12 16 18 20 22 24 26',
    'jpn/idlocal.bin':
        '25 36-38 41 43-45 48-51 55-60 62-67 73-74 77 79 84 90-94 96-97 105 108-110 113-114 116-119 '
        '122-129 133-135 137-143 145 147 150 152-154 156-157 159-163 167-169 171-173 176-178 180-183 '
        '185-187 189-197 199-200 203 205-209 211 214-216 225-229 233-236 239-242 246-260 263-268 270 282 '
        '285 288 291 294 297 300 303 306 309 312 315 318 321 324 327-328 331 334 337 340 343 346 349 352 '
        '357 364-436 440-532 534-578 583-612 614-621 623-670 673',
    'jpn/logic_keyword_local.bin':
        '4-5 8-9 11 13 16-21 23 25-28 30 33-35 39-42 44-50 52-62 80-92 94-95 98-110 112 116-118 121-123 '
        '125-130 132-133 138-139 143 145 150-155 157 159-160 162 164 167-169 173-176 178-184 186-196 '
        '214-226 228-229 231-244 246 250-253 255-257 259-264 266-267',
    'jpn/modelitemlocal.bin':
        '1',
    'jpn/opening_local.bin':
        '0 13-14',
    'jpn/save_local.bin':
        '1-2',
    'jpn/title_local.bin':
        '0-2',
    'jpn/upcut_local.bin':
        '2 6 8-9 18-20 28 32 34 36 40 42 48 52 54 58 60 66 72 74 76 78 80 82 84 86 94 96 98 100 102 104 '
        '106 108 110 112 114 116 118-120 122 124 126 128 130 134 136 138-200 206 208 210 212 214 216-217 222 '
        '224 226 228 230 232 234 238 240 242 244 246 248 250 252 254 256 258 260-261 264 266 268-270 274 '
        '276 278 280 282 284 286 288 290 292 294 296',
}.items()}
# blank pictures. Measured on 1.11.6 and on the build after it: the most common pixel value is at most 0.9961 of a
# redrawn picture (upcut_local 94), so MOST_ONE_VALUE sits only 0.2% above that: it leaves 0.2% of other pixels where
# the emptiest picture today has 0.39%. At most 5 of 16 equal parts of a picture are one colour where the fan's part is
# not (upcut_local 212), limit FLAT_PARTS. A redrawn palette makes at most 0.019 more of its picture black than the
# fan's does (upcut_local 261), limit BLACK_MORE.
MOST_ONE_VALUE = 0.998
MOST_ONE_TILE = 0.9       # of a screen map's entries (title_local 2: 0.41 today, the fan's 0.34)
FLAT_PARTS = 6
FLAT_CONTAINERS = ('jpn/opening_local.bin', 'jpn/save_local.bin', 'jpn/title_local.bin', 'jpn/upcut_local.bin')
BLACK_MORE = 0.10
ONE_COLOUR = 0.9       # of a redrawn palette's entries (today at most 0.56, upcut_local 19)
BLACK_CONTAINERS = ('jpn/opening_local.bin', 'jpn/upcut_local.bin')     # palette entry = picture entry + 1
# sound: the files the voice step rewrites, the sample rates it writes, and the longest run of one byte value in a
# sample (today at most 0.059 of its data, the fan's own samples reach 0.173; silence is 1.0)
SOUND_CHANGED = (412, 413, 414, 415, 416, 417, 452, 454, 473, 491, 492, 493, 494, 495, 496, 497, 498, 539, 583, 584)
SOUND_RATES = (22050, 32000)
SAMPLE_RUN = 0.25
# arm9, arm7, both overlay tables and every overlay: of the fan ROM, and with the picture decoder guard (the port's only code change)
CODE_SHA256 = {False: 'e99aa2a1759083cbfcdc74bb1156930c0fc76d6ae67be5e2ca4f4bee6a834481',
               True: 'd7aca24722f9ff7e99ff5aecc77562dfbf5958cce582751c6dcab6466f57d87e'}
LOW_NIBBLE = bytes(v & 15 for v in range(256))
HIGH_NIBBLE = bytes(v >> 4 for v in range(256))


def _headers(dec):
    """[(position, the header bytes)] of every graphic part in a decoded entry."""
    out = []
    for m in GRAPHIC_MAGIC:
        p = dec.find(m)
        while p >= 0:
            out.append((p, dec[p:p + (48 if m in (b'RGCN', b'BTX0') else 40)]))
            p = dec.find(m, p + 4)
    return out


def _zero_run(b):
    return max((len(m) for m in re.findall(rb'\x00+', b)), default=0)


def _pixels(dec):
    """-> (the pixel bytes, True for 4 bits a pixel) of the RGCN in a decoded entry, or None."""
    p = dec.find(b'RAHC')
    if p < 0:
        return None
    depth = struct.unpack_from('<I', dec, p + 12)[0]
    size, off = struct.unpack_from('<II', dec, p + 24)
    return dec[p + 8 + off:p + 8 + off + size], depth == 3


def _counts(pixels):
    """-> [how many pixels have each value 0..255]."""
    data, four = pixels
    parts = (data.translate(LOW_NIBBLE), data.translate(HIGH_NIBBLE)) if four else (data,)
    total = collections.Counter()
    for p in parts:
        total.update(p)
    return [total[v] for v in range(256)]


def _flat_parts(pixels):
    """-> for each of 16 equal parts of the picture, is it one colour."""
    data, four = pixels
    n = len(data) // 16
    out = []
    for k in range(16):
        s = set(data[k * n:(k + 1) * n])
        out.append(len(s) == 1 and (not four or min(s) & 15 == min(s) >> 4))
    return out


def check_picture(name, what, built, fan):
    """Check x (blank pictures) on one changed decoded entry."""
    if built[:4] == b'RLCN':
        at = built.find(b'TTLP')
        size, off = struct.unpack_from('<II', built, at + 16)
        colours = struct.unpack_from('<%dH' % (size // 2), built, at + 8 + off)
        n = collections.Counter(colours).most_common(1)[0][1]
        if n > ONE_COLOUR * len(colours):
            raise BufCheckError('%s: %d of the %d colours of the palette are the same (blank)' % (what, n, len(colours)))
    if built[:4] == b'RCSN':
        at = built.find(b'NRCS')
        size = struct.unpack_from('<I', built, at + 16)[0]
        tiles = struct.unpack_from('<%dH' % (size // 2), built, at + 20)
        n = collections.Counter(tiles).most_common(1)[0][1]
        if n > MOST_ONE_TILE * len(tiles):
            raise BufCheckError('%s: %d of the %d places of the screen map hold one tile (blank)' % (what, n, len(tiles)))
    if built[:4] == b'BTX0':
        import bag_tex
        try:
            textures = bag_tex.parse(built)['textures']
        except (bag_tex.BagTexError, struct.error) as e:
            raise BufCheckError('%s: its textures cannot be read (%s)' % (what, e))
        for tex, t in sorted(textures.items()):
            data, old_data = (d[t['off']:t['off'] + t['size']] for d in (built, fan))
            if data and data != old_data:
                share = collections.Counter(data).most_common(1)[0][1] / len(data)
                if share > MOST_ONE_VALUE:
                    raise BufCheckError('%s: texture %s is blank (%.4f of its bytes have one value, limit %.3f)'
                                        % (what, tex, share, MOST_ONE_VALUE))
    new = _pixels(built)
    if new is None or not new[0]:
        return
    counts = _counts(new)
    if max(counts) > MOST_ONE_VALUE * sum(counts):
        raise BufCheckError('%s: the picture is blank (%.4f of its pixels have one value, limit %.3f)'
                            % (what, max(counts) / sum(counts), MOST_ONE_VALUE))
    old = _pixels(fan)
    if name in FLAT_CONTAINERS and old is not None and len(old[0]) == len(new[0]):
        n = sum(a and not b for a, b in zip(_flat_parts(new), _flat_parts(old)))
        if n > FLAT_PARTS:
            raise BufCheckError('%s: %d of 16 parts of the picture are one colour where the fan\'s are not (limit %d)'
                                % (what, n, FLAT_PARTS))


def _black_share(picture, palette):
    at = palette.find(b'TTLP')
    size, off = struct.unpack_from('<II', palette, at + 16)
    colours = struct.unpack_from('<%dH' % (size // 2), palette, at + 8 + off)
    counts = _counts(_pixels(picture))
    return sum(n for v, n in enumerate(counts[:len(colours)]) if not colours[v] & 0x7FFF) / sum(counts)


def check_sweep(name, built, fan):
    """Check x on one container. -> number of entries that differ from the fan's (raises when there are none)."""
    pt, ft = _table(built), _table(fan)
    if len(pt) != len(ft):
        raise BufCheckError('%s has %d slots, the fan %d' % (name, len(pt), len(ft)))
    live = [[i for i, (_o, s) in enumerate(t) if s & 0x7FFFFFFF] for t in (pt, ft)]
    if live[0] != live[1]:
        raise BufCheckError('%s: the empty slots are not the fan\'s' % name)
    if len({pt[i][0] for i in live[0]}) < len({ft[i][0] for i in live[1]}):
        raise BufCheckError('%s: two slots point at the same entry where the fan\'s do not' % name)
    ends = []
    for t, d, idx in ((pt, built, live[0]), (ft, fan, live[1])):
        offs = sorted({t[i][0] for i in idx}) + [len(d)]
        ends.append(dict(zip(offs, offs[1:])))
    changed = 0
    for i in live[0]:
        what = '%s entry %d' % (name, i)
        size = pt[i][1] & 0x7FFFFFFF
        want = SWEEP_SIZE.get((name, i))
        if want is None:
            if pt[i][1] != ft[i][1]:
                raise BufCheckError('%s: table field %#x, the fan\'s %#x' % (what, pt[i][1], ft[i][1]))
        elif size != want or (pt[i][1] ^ ft[i][1]) & 0x80000000:
            raise BufCheckError('%s: table field %#x, expected %d decoded bytes' % (what, pt[i][1], want))
        a = built[pt[i][0]:ends[0][pt[i][0]]]
        b = fan[ft[i][0]:ends[1][ft[i][0]]]
        if a == b:
            continue
        x, y = (_decode(v, what) if t[i][1] & 0x80000000 else v[:t[i][1] & 0x7FFFFFFF] for v, t in ((b, ft), (a, pt)))
        if len(y) != size:
            raise BufCheckError('%s decodes to %d bytes, the table says %d (a cut stream)' % (what, len(y), size))
        if x == y:
            continue
        changed += 1
        if want is None:
            for p, h in _headers(x):
                if y[p:p + len(h)] != h:
                    raise BufCheckError('%s: the graphic header at %#x is not the fan\'s' % (what, p))
        else:
            h = b''.join(v for _p, v in _headers(y))
            if hashlib.sha256(h).hexdigest() != IDLOCAL_25_HEADERS:
                raise BufCheckError('%s: its graphic headers are not the ones the build writes' % what)
        if name != 'jpn/upcut_local.bin' and _zero_run(y) - _zero_run(x) > ZERO_RUN_SHARE * len(y):
            raise BufCheckError('%s: %d zero bytes in a row where the fan has %d (of %d): the stream looks zeroed'
                                % (what, _zero_run(y), _zero_run(x), len(y)))
        if i not in REDRAWN[name]:
            raise BufCheckError('%s is not the fan\'s picture, and no step redraws it' % what)
        check_picture(name, what, y, x)
        if name in BLACK_CONTAINERS and y[:4] == b'RLCN' and i - 1 in live[0]:
            pics = []
            for t, d, e in ((pt, built, ends[0]), (ft, fan, ends[1])):
                st = d[t[i - 1][0]:e[t[i - 1][0]]]
                pics.append(_decode(st, what) if t[i - 1][1] & 0x80000000 else st[:t[i - 1][1] & 0x7FFFFFFF])
            if _pixels(pics[0]) is not None and _pixels(pics[1]) is not None:
                new_black, fan_black = _black_share(pics[0], y), _black_share(pics[1], x)
                if new_black - fan_black > BLACK_MORE:
                    raise BufCheckError('%s: with this palette %.3f of its picture is black, with the fan\'s %.3f'
                                        % (what, new_black, fan_black))
    if not changed:
        raise BufCheckError('%s: no entry differs from the fan\'s, so nothing was checked' % name)
    return changed


def check_spt_fan(spt, fan_spt):
    """Check u. -> (slots held to the fan's bytes, rows bounds-checked)."""
    pt, ft = _table(spt), _table(fan_spt)
    if len(pt) != len(ft):
        raise BufCheckError('spt has %d slots, the fan %d' % (len(pt), len(ft)))
    for i, ((_o, l), (_p, m)) in enumerate(zip(pt, ft)):
        if bool(l) != bool(m):
            raise BufCheckError('spt slot %d: size %d, the fan\'s %d' % (i, l, m))
    spans = sorted((o, o + l, i) for i, (o, l) in enumerate(pt) if l)
    for (_a, end, i), (start, _b, j) in zip(spans, spans[1:]):
        if start < end:
            raise BufCheckError('spt slots %d and %d share their bytes' % (i, j))
    built, fan = spt_entries(spt), spt_entries(fan_spt)
    same, rows = 0, 0
    for i, ent in sorted(built.items()):
        if i in SPT_EXEMPT or not _is_spt(fan[i]):
            same += 1
            if ent != fan[i]:
                raise BufCheckError('spt entry %d is not the fan\'s bytes' % i)
            continue

        def outside(e):
            h, recs = parse(e, ds=True)
            starts = [h['dstart']] + [r[1] for r in recs]
            lens = [h['lead']] + [r[2] for r in recs]
            return len(starts), {r for r, (a, n) in enumerate(zip(starts, lens)) if a < h['recend'] - 4 or a + 2 * n > len(e)}

        try:
            n, bad = outside(ent)
        except (struct.error, ValueError) as e:
            raise BufCheckError('spt entry %d: its row table does not parse (%s)' % (i, e))
        rows += n
        new = sorted(bad - outside(fan[i])[1])
        if new:
            raise BufCheckError('spt entry %d row %d lies outside the entry' % (i, new[0]))
    if not same or not rows:
        raise BufCheckError('check u compared nothing')
    return same, rows


def check_desc_rows(entries):
    """Check v. -> (rows, longest line)."""
    rows, best = 0, 0
    for i in DESC_ENTRIES:
        ent = entries.get(i)
        if ent is None or not _is_spt(ent):
            raise BufCheckError('description entry %d is missing or not a script' % i)
        for r, _a, _ln, u in all_strings(ent, ds=True):
            lines, k = [0], 0
            while k < len(u):
                v = u[k]
                if _skip_code(v):
                    k += 1 + ARITY.get(v, 0)
                    continue
                if v == 0x0A:
                    lines.append(0)
                else:
                    lines[-1] += 1
                k += 1
            rows += 1
            if len(lines) > DESC_LINES or max(lines) > DESC_LINE_LIMIT:
                raise BufCheckError('description %d row %d: %d lines, the longest %d units (limits %d and %d)'
                                    % (i, r, len(lines), max(lines), DESC_LINES, DESC_LINE_LIMIT))
            best = max(best, max(lines))
    if not rows:
        raise BufCheckError('check v compared nothing')
    return rows, best


def check_cutdata_slots(cd, fan_cd):
    """Check w. -> slots checked."""
    pt, ft = _table(cd), _table(fan_cd)
    if len(pt) != len(ft):
        raise BufCheckError('cutdata has %d slots, the fan %d' % (len(pt), len(ft)))

    def decoded(d, t, i):
        o, s = t[i]
        end = min([q for q, z in t if z and q > o] + [len(d)])
        out = _decode(d[o:end], 'cutdata slot %d' % i) if s & 0x80000000 else d[o:o + (s & 0x7FFFFFFF)]
        if len(out) != s & 0x7FFFFFFF:
            raise BufCheckError('cutdata slot %d decodes to %d bytes, table says %d' % (i, len(out), s & 0x7FFFFFFF))
        return out

    live = [i for i, (_o, s) in enumerate(ft) if s]
    for i, ((_o, s), (_p, z)) in enumerate(zip(pt, ft)):
        if bool(s) != bool(z):
            raise BufCheckError('cutdata slot %d: size %#x, the fan\'s %#x' % (i, s, z))
    if len({pt[i][0] for i in live}) != len({ft[i][0] for i in live}):
        raise BufCheckError('cutdata: two slots point at the same place')
    for i in live:
        blob = decoded(cd, pt, i)
        records = struct.unpack_from('<H', blob, 4)[0] if len(blob) >= 8 else -1
        if len(blob) != 20 + 44 * records:
            raise BufCheckError('cutdata slot %d declares %d records in %d bytes (expected %d)'
                                % (i, records, len(blob), 20 + 44 * records))
        if i != CUT_SLOT and blob != decoded(fan_cd, ft, i):
            raise BufCheckError('cutdata slot %d is not the fan\'s data' % i)
    if not live:
        raise BufCheckError('check w compared nothing')
    return len(live)


def check_untouched(rom, dumpdir):
    """Check x (files). Every file of dumpdir/ds_fan the port does not rewrite is the fan's. -> how many."""
    root = os.path.join(dumpdir, 'ds_fan')
    n = 0
    for folder, _dirs, files in os.walk(root):
        for f in files:
            path = os.path.relpath(os.path.join(folder, f), root).replace(os.sep, '/')
            if path in REWRITTEN:
                continue
            with open(os.path.join(folder, f), 'rb') as h:
                if rom_file(rom, path) != h.read():
                    raise BufCheckError('%s is not the fan\'s file; the port does not rewrite it' % path)
            n += 1
    if n < 30:
        raise BufCheckError('only %d untouched files compared (dump/ds_fan incomplete?)' % n)
    return n


def check_fan(rom, dumpdir):
    """Checks u to x. -> the summary."""
    def fan(path):
        with open(os.path.join(dumpdir, 'ds_fan', *path.split('/')), 'rb') as f:
            return f.read()

    spt = rom_file(rom, 'jpn/spt.bin')
    same, rows = check_spt_fan(spt, fan('jpn/spt.bin'))
    n_desc, desc = check_desc_rows(spt_entries(spt))
    n_cut = check_cutdata_slots(rom_file(rom, 'com/cutdata.bin'), fan('com/cutdata.bin'))
    swept = sum(check_sweep(p, rom_file(rom, p), fan(p)) for p in SWEEP)
    return ('(u) %d script slots the fan\'s bytes, %d rows inside their entries; (v) %d description rows, longest line %d; '
            '(w) %d cutdata slots; (x) %d changed entries of %d containers decode in full with the fan\'s headers, %d '
            'other files the fan\'s' % (same, rows, n_desc, desc, n_cut, swept, len(SWEEP), check_untouched(rom, dumpdir)))


def check_sound(built, fan):
    """Check y (sound). -> (files changed, samples checked in them)."""
    def parts(d, built=False):
        if d[:4] != b'SDAT' or (built and struct.unpack_from('<I', d, 8)[0] != len(d)):   # the fan's own field is 65 short
            raise BufCheckError('kenji2_sound.sdat: header size field is not the file length %d' % len(d))
        fat_off = struct.unpack_from('<I', d, 0x20)[0]
        nf = struct.unpack_from('<I', d, fat_off + 8)[0]
        fat = [struct.unpack_from('<II', d, fat_off + 12 + 16 * i) for i in range(nf)]
        for i, (o, s) in enumerate(fat):
            if o + s > len(d) or (i and o < sum(fat[i - 1])):
                raise BufCheckError('kenji2_sound.sdat: file %d runs outside its place' % i)
        return [d[o:o + s] for o, s in fat]

    new, old = parts(built, True), parts(fan)
    if not new or len(new) != len(old):
        raise BufCheckError('kenji2_sound.sdat holds %d files, the fan\'s %d' % (len(new), len(old)))
    for at, block in ((0x10, 'SYMB'), (0x18, 'INFO')):
        a, b = (d[o:o + s] for d, (o, s) in ((built, struct.unpack_from('<II', built, at)),
                                              (fan, struct.unpack_from('<II', fan, at))))
        if a != b:
            raise BufCheckError('kenji2_sound.sdat: the %s block is not the fan\'s' % block)
    changed, samples = set(), 0
    for i, (f, g) in enumerate(zip(new, old)):
        if f == g:
            continue
        changed.add(i)
        what = 'kenji2_sound.sdat file %d' % i
        if f[:4] != g[:4] or struct.unpack_from('<I', f, 8)[0] != len(f):
            raise BufCheckError('%s: not a %r of its own size' % (what, g[:4]))
        if i not in SOUND_CHANGED or f[:4] != b'SWAR':
            raise BufCheckError('%s differs from the fan\'s, and the voice step rewrites only its %d sample archives'
                                % (what, len(SOUND_CHANGED)))
        count = struct.unpack_from('<I', f, 0x38)[0]
        if count != struct.unpack_from('<I', g, 0x38)[0] or not count:
            raise BufCheckError('%s holds %d samples, not the fan\'s number' % (what, count))
        offs = list(struct.unpack_from('<%dI' % count, f, 0x3C)) + [len(f)]
        fan_offs = struct.unpack_from('<%dI' % count, g, 0x3C)
        for k, (a, b) in enumerate(zip(offs, offs[1:])):
            kind, loop, rate, _time, start, length = struct.unpack_from('<BBHHHI', f, a)
            if loop != g[fan_offs[k] + 1]:
                raise BufCheckError('%s sample %d: loop flag %d, the fan\'s %d' % (what, k, loop, g[fan_offs[k] + 1]))
            if rate not in SOUND_RATES:
                raise BufCheckError('%s sample %d: sample rate %d Hz' % (what, k, rate))
            data = f[a + 12:b]
            run = max((sum(1 for _ in grp) for _v, grp in itertools.groupby(data)), default=0)
            if run > SAMPLE_RUN * len(data):
                raise BufCheckError('%s sample %d: %d of its %d bytes are one value in a row (silent?)'
                                    % (what, k, run, len(data)))
            if kind > 2 or not 0 <= b - (a + 12 + 4 * (start + length)) < 4:
                raise BufCheckError('%s sample %d: its length does not end where the next one starts' % (what, k))
            samples += 1
    if len(changed) != len(SOUND_CHANGED) or not samples:
        raise BufCheckError('kenji2_sound.sdat: %d files changed, the voice step changes %d (it did not run fully?)'
                            % (len(changed), len(SOUND_CHANGED)))
    return len(changed), samples


def code_parts(rom):
    """arm9, arm7, the two overlay tables and every overlay of a ROM image."""
    def u(at):
        return struct.unpack_from('<I', rom, at)[0]
    out = [rom[u(0x20):u(0x20) + u(0x2C)], rom[u(0x30):u(0x30) + u(0x3C)]]
    for at in (0x50, 0x58):
        table = rom[u(at):u(at) + u(at + 4)]
        out.append(table)
        for k in range(len(table) // 32):
            a, b = struct.unpack_from('<II', rom, u(0x48) + 8 * struct.unpack_from('<I', table, 32 * k + 24)[0])
            out.append(rom[a:b])
    return out


# the picture decoder guard (arm9_guard.py), written out a second time: address in the game -> the word it must hold
GUARD_WORDS = {
    0x01FF82B4: 0xE5960094, 0x01FF82B8: 0xE1A00400, 0x01FF82BC: 0xE3800011, 0x01FF82C0: 0xE58D0000, 0x01FF82C4: 0xEA000003,
    0x01FF8404: 0xE5970094, 0x01FF8408: 0xE1A00400, 0x01FF840C: 0xE3800011, 0x01FF8410: 0xE5840000, 0x01FF8414: 0xEA000003,
    0x01FF85A0: 0xE2544001, 0x01FF85AC: 0x12577001,
    0x0202BE2C: 0xE751500C, 0x0202BE30: 0xE1415095, 0x0202BE34: 0xE2811001, 0x0202BE38: 0xE2522001, 0x0202BE3C: 0x12533001,
    0x0202BE40: 0xCAFFFFF9}


ARM9_TAIL = bytes.fromhex('2106c0de880b000000000000')


def unpack_in_place(arm9):
    """The ARM9 unpacked the way the console does it: backwards, over its own packed bytes, in one buffer."""
    total = len(arm9)
    x, grow = struct.unpack_from('<II', arm9, total - 8) if total >= 8 else (0, 0)
    buf = bytearray(arm9) + bytearray(grow if grow < 0x400000 else 0)
    src, dst, stop = total - (x >> 24), len(buf), total - (x & 0xFFFFFF)
    if not 0 <= stop < src <= total - 8 or not 0 < grow < 0x400000:
        raise BufCheckError('the arm9 code\'s packing footer makes no sense')
    while src > stop:
        src -= 1
        flags = buf[src]
        for bit in range(7, -1, -1):
            if src <= stop:
                break
            if flags >> bit & 1:
                src -= 2
                v = buf[src + 1] << 8 | buf[src]
                if dst - (v >> 12) - 3 < stop or dst + (v & 0xFFF) + 2 >= len(buf):
                    raise BufCheckError('the arm9 code is damaged: it does not unpack')
                for _ in range((v >> 12) + 3):
                    dst -= 1
                    buf[dst] = buf[dst + (v & 0xFFF) + 3]
            else:
                src -= 1
                dst -= 1
                if dst < stop:
                    raise BufCheckError('the arm9 code is damaged: it does not unpack')
                buf[dst] = buf[src]
    if src != stop or dst != stop:
        raise BufCheckError('the arm9 code does not unpack to its start')
    return bytes(buf)


def check_guard(arm9, fan9):
    """The ARM9 is the fan's with GUARD_WORDS and nothing else, in the same number of bytes."""
    if len(arm9) != len(fan9) or not 8 <= arm9[-5] <= 11 or arm9[-8:-5] != fan9[-8:-5] or arm9[-4:] != fan9[-4:]:
        raise BufCheckError('the arm9 code is packed to another size than the fan\'s')
    if arm9[-arm9[-5]:-8] != b'\xff' * (arm9[-5] - 8):
        raise BufCheckError('the arm9 code\'s filler bytes are not the packer\'s')
    want = bytearray(unpack_in_place(fan9))
    for addr, word in GUARD_WORDS.items():
        struct.pack_into('<I', want, addr - 0x02000000 if addr >= 0x02000000 else addr - 0x01FF8000 + 0x741C0, word)
    if unpack_in_place(arm9) != want:
        raise BufCheckError('the arm9 code is not the fan\'s with the picture decoder guard')


def code_hash(parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(struct.pack('<I', len(p)))
        h.update(p)
    return h.hexdigest()


def arm9_tail(rom):
    """The 12 bytes the SDK keeps straight after the arm9 (magic, module parameter offset, 0); no header size covers them."""
    at = sum(struct.unpack_from('<I', rom, k)[0] for k in (0x20, 0x2C))
    return bytes(rom[at:at + 12])


def check_code(rom, fan_rom=None, guarded=True):
    """Check y (code). The code is the fan's with the picture decoder guard (arm9_guard.py; guarded=False: without it, for
    --any-rom): compared with fan_rom's when given, and byte for byte with CODE_SHA256 unless fan_rom is another ROM.
    -> the number of parts."""
    try:
        parts = code_parts(rom)
    except BufCheckError:
        raise
    except (struct.error, IndexError, ValueError) as e:
        raise BufCheckError('the ROM is cut short or its code tables are damaged (%s)' % e) from e
    same = arm9_tail(rom) == (ARM9_TAIL if fan_rom is None else arm9_tail(fan_rom))
    if fan_rom is not None:
        fan = code_parts(fan_rom)
        if guarded:
            check_guard(parts[0], fan[0])
        same = same and parts[bool(guarded):] == fan[bool(guarded):]
    if fan_rom is None or code_hash(fan) == CODE_SHA256[False]:
        same = same and code_hash(parts) == CODE_SHA256[bool(guarded)]
    if not same:
        raise BufCheckError('arm9, arm7 or an overlay is not the expected code')
    return len(parts)


def check_banner(rom, fan_rom=None):
    """Check y (banner). The icon is the fan's: compared with fan_rom's when given, else with BANNER_ICON_SHA256.
    -> the number of titles."""
    from banner import crc16
    off = struct.unpack_from('<I', rom, 0x68)[0]
    block = rom[off:off + 0x840]
    if not off or len(block) != 0x840 or struct.unpack_from('<H', block, 0)[0] != 1:
        raise BufCheckError('no version 1 banner at %#x' % off)
    if struct.unpack_from('<H', block, 2)[0] != crc16(block[0x20:0x840]):
        raise BufCheckError('the banner CRC does not match its contents')
    icon = block[0x20:0x240]
    if fan_rom is not None:
        at = struct.unpack_from('<I', fan_rom, 0x68)[0]
        same = icon == fan_rom[at + 0x20:at + 0x240]
    else:
        same = hashlib.sha256(icon).hexdigest() == BANNER_ICON_SHA256
    if not same:
        raise BufCheckError('the banner icon is not the fan\'s')
    for k in range(6):
        units = struct.unpack_from('<128H', block, 0x240 + 0x100 * k)
        if 0 not in units or not units[0]:
            raise BufCheckError('banner title %d is empty or not terminated' % k)
    return 6


def run_final(rom_path, dumpdir, fan_rom=None, guarded=True):
    """Every check on the FINISHED ROM (after voices, compact, banner and the guard). Returns the summary; raises BufCheckError."""
    line = run(rom_path, dumpdir)
    with open(rom_path, 'rb') as f:
        rom = f.read()
    with open(os.path.join(dumpdir, 'ds_fan', 'com', 'kenji2_sound.sdat'), 'rb') as f:
        fan_sound = f.read()
    changed, samples = check_sound(rom_file(rom, 'com/kenji2_sound.sdat'), fan_sound)
    base = None
    if fan_rom is not None:
        with open(fan_rom, 'rb') as f:
            base = f.read()
    return ('finished ROM: %s; (y) sound: %d changed files, %d samples end where they should; banner CRC, icon and %d '
            'titles; %d code parts the fan\'s%s' % (line, changed, samples, check_banner(rom, base), check_code(rom, base, guarded),
                                              ' (arm9 with the picture decoder guard)' if guarded else ''))


def run(rom_path, dumpdir):
    """Check the built ROM at rom_path against the fan's idlocal in dumpdir.
    Returns the summary line; raises BufCheckError."""
    with open(rom_path, 'rb') as f:
        rom = f.read()
    with open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'idlocal.bin'), 'rb') as f:
        fan = f.read()
    spt, idl, cut = rom_files(rom)
    line = check_blobs(spt, idl, cut, fan)
    line += '; ' + check_fan(rom, dumpdir)
    with open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'logic_keyword_local.bin'), 'rb') as f:
        fan_logic = f.read()
    n, past = check_logic_cards(rom_file(rom, 'jpn/logic_keyword_local.bin'), fan_logic)
    n_named = check_logic_names(rom_file(rom, 'jpn/logic_keyword_local.bin'), fan_logic)
    ps = ', '.join('%d (%d->%d bytes)' % (k, v[0], v[1]) for k, v in sorted(past.items())) or 'none'
    with open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'modelitemlocal.bin'), 'rb') as f:
        fan_model = f.read()
    g_size, g_stored, g_fan = check_model_item(rom_file(rom, 'jpn/modelitemlocal.bin'), fan_model)
    with open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'cutobj_local.bin'), 'rb') as f:
        fan_co = f.read()
    h = check_rooms(rom_file(rom, 'jpn/idlocal.bin'), fan, rom_file(rom, 'jpn/cutobj_local.bin'), fan_co)
    hs = ', '.join('%s %d decodes %d, stored %d of the fan\'s %d' % ((k[0], k[1]) + v) for k, v in sorted(h.items()))
    with open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'opening_local.bin'), 'rb') as f:
        fan_opening = f.read()
    i_size, i_stored, i_fan = check_opening_card(rom_file(rom, 'jpn/opening_local.bin'), fan_opening)
    with open(os.path.join(dumpdir, 'ds_fan', 'com', 'idcom.bin'), 'rb') as f:
        fan_idcom = f.read()
    j_icons = check_idcom_icons(rom_file(rom, 'com/idcom.bin'), fan_idcom)
    js = ', '.join('%d decodes to %d like the fan, stream %d of the fan\'s %d' % ((k,) + v) for k, v in sorted(j_icons.items()))
    k_plates = check_plates(rom_file(rom, 'jpn/idlocal.bin'), fan)
    k_over = sorted(i for i, v in k_plates.items() if v[1] > v[2])
    ks = ("%d redrawn nameplates decode to the fan's size and differ only in tile data, %d stored inside the fan's slot, "
          "%d over it (%s), the other plate slots are the fan's bytes"
          % (len(k_plates), len(k_plates) - len(k_over), len(k_over),
             ', '.join('%d: %d of %d' % (i, k_plates[i][1], k_plates[i][2]) for i in k_over) or 'none'))
    with open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'upcut_local.bin'), 'rb') as f:
        fan_up = f.read()
    k_ent = check_bigg(rom_file(rom, 'jpn/idlocal.bin'), fan, rom_file(rom, 'jpn/upcut_local.bin'), fan_up,
                       rom_file(rom, 'jpn/cutobj_local.bin'), fan_co)
    obs = ', '.join('%s %d decodes %d, stored %d of the fan\'s %d' % ((k[0], k[1]) + v) for k, v in sorted(k_ent.items()))
    l_ent = check_markers(rom_file(rom, 'jpn/cutobj_local.bin'), fan_co)
    cutchg = '(%s)' % ' '.join(str(e) for e in CUTOBJ_CHANGED)
    ls = ', '.join('entry %d decodes %d, stored %d of the fan\'s %d' % ((k[1],) + v) for k, v in sorted(l_ent.items()))
    with open(os.path.join(dumpdir, 'ds_fan', 'com', 'logic_keyword.bin'), 'rb') as f:
        fan_lk = f.read()
    m_up = check_item_pics(rom_file(rom, 'jpn/upcut_local.bin'), fan_up)
    n_btn = check_menu_button(rom_file(rom, 'jpn/idlocal.bin'), fan)
    m_lk = check_idcom_icons(rom_file(rom, 'com/logic_keyword.bin'), fan_lk, LOGIC_ICON_ENTRIES, 'logic_keyword.bin')
    ms = ', '.join('upcut_local %d decodes to %d like the fan, stream %d of the fan\'s %d' % ((k,) + v) for k, v in sorted(m_up.items()))
    p_ent = check_plans(rom_file(rom, 'jpn/idlocal.bin'), fan, rom_file(rom, 'jpn/upcut_local.bin'), fan_up)
    p_ent.update(check_plan_sprites(rom_file(rom, 'jpn/cutobj_local.bin'), fan_co))
    ps_ = ', '.join("%s %d decodes %d, stored %d of the fan's %d" % ((k[0], k[1]) + v) for k, v in sorted(p_ent.items()))
    ms += '; logic_keyword.bin in place: ' + ', '.join('%d decodes to %d, stream %d of the fan\'s %d' % ((k,) + v) for k, v in sorted(m_lk.items()))
    nparts = []
    for cont in sorted(NURSE_ENTRIES):
        with open(os.path.join(dumpdir, 'ds_fan', *cont.split('/')), 'rb') as f:
            fan_c = f.read()
        for k, v in sorted(check_nurse(cont, rom_file(rom, cont), fan_c).items()):
            nparts.append('%s %d decodes to %d like the fan, stream %d of the fan\'s %d' % ((cont, k) + v))
    sparts = []
    for cont in sorted(SIGN_ENTRIES):
        with open(os.path.join(dumpdir, 'ds_fan', *cont.split('/')), 'rb') as f:
            fan_c = f.read()
        for k, v in sorted(check_signs(cont, rom_file(rom, cont), fan_c).items()):
            sparts.append('%s %d decodes to %d like the fan, stream %d of the fan\'s %d' % ((cont, k) + v))
    return ('%s; (f) logic cards: %d checked, every OBJ inside the RGCN bytes, cards with OBJs past the '
            'declared data (rewritten, no fan tail): %s, %d punctuation-matched name cards rewritten; (g) modelitemlocal entry %d decodes to %d bytes like '
            "the fan's, stored %d of the fan's %d, the other entries are the fan's bytes; "
            "(h) room names: %s, the cutobj_local entries outside %s are the fan's bytes; "
            "(i) opening_local entry %d decodes to %d bytes like the fan's, stored %d of the fan's %d, "
            "every table field the fan's; "
            "(j) idcom.bin icons written in place, or the file laid out again when an icon is stored larger (table slots and "
            "sizes, order, alignment and every other entry the fan's), icons: %s; "
            "(k) nameplates: %s; "
            "(l) marker letters (cutobj_local), tile data only in the entries no other step changes: %s; "
            "(m) item pictures, same decoded size, stored no larger (the two keycard log pictures excepted), palette the fan's: %s; "
            "(n) menu button: idlocal %d decodes to %d like the fan, stream %d of the fan's %d; "
            "(o) Bigg Building: %s, the cutobj_local entries outside %s are the fan's bytes; "
            "(p) map pieces and plans in Capcom's wording: %s; "
            "(q) the nurse's cap written in place (com/idcom.bin read through its own table), every other entry the fan's: %s; "
            "(s) background signs written in place, tables and every other entry the fan's: %s"
            % (line, n, ps, n_named, MODEL_ENTRY, g_size, g_stored, g_fan, hs, cutchg,
               OPENING_GFX, i_size, i_stored, i_fan, js, ks, ls, ms, MENU_TILES, n_btn[0], n_btn[1], n_btn[2],
               obs, cutchg, ps_, ', '.join(nparts), ', '.join(sparts)))


if __name__ == '__main__':
    # python tools/bufcheck.py <finished rom> [dump [fan rom]]
    print(run_final(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'dump', sys.argv[3] if len(sys.argv) > 3 else None))
