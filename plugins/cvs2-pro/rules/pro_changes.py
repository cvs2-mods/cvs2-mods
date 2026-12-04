#!/usr/bin/env python3
"""CvS2 PRO rule changes, one entry per hook of the decomp's port/tools/rule_hooks.txt (rules/build_rules.py).

Each entry is (TU, function, [(old, new)], prelude): `old` must occur exactly once in the vanilla body of the
function, or the build stops (a stale change). The changes are the PRO patch's game-logic edits; the cave code of
the PRO ELF (0x37D300-0x37D637) is written out as plain C here. Data patches stay in data_patches.bin.

The PRO data patches (data_patches.bin of the pack) are written over the guest image after port_guest_image_init;
--patches checks that none of them covers a word the start-up fix-ups write (a function pointer, P152).

Usage: pro_rules.py SNAPSHOT_DIR        rewrite the TUs in place
       pro_rules.py --check SRC_DIR     apply to copies in memory and report (test_pro_rules.py)
       pro_rules.py --patches GUEST_FIXUPS_C DATA_PATCHES_BIN   list patched fix-up words (exit 1 if any)"""

# The roll-cancel cave 0x37D300 (called first by pl_special_set 0x27453C and pl_super_set 0x2745FC): after a roll
# (pl_escape_set sets unk_14F[0] = 0x1B) a special or super costs 18 guard meter, or is not a roll cancel under 15.
# The cave ends with a0 = s2 and the caller goes on with that a0 (UNVERIFIED that s2 holds wk at every caller); the
# C passes wk.
ROLL_CANCEL = '''
void ef_pgcancel2_set(u8 *arg0, s16 arg1, s16 arg2);
static void pro_roll_cancel(PLW *wk) {
    s8 g;
    if (wk->unk_14F[0] == 0) return;
    g = wk->guard_bar;
    if (g - 15 < 0) {
        wk->unk_14F[0] = 0;
        return;
    }
    wk->guard_bar = g - 18;
    if ((s8)(g - 18) < 0) wk->guard_bar = 0;
    wk->guard_delay = (s8)240;
    gc_ctr_set(wk);
    ef_pgcancel2_set((u8 *)wk, wk->pos_x, 56);
}
'''

# (TU, function, [(old, new)], text added before the PRO bodies of that TU)
CHANGES = [
    # 0x271764: roll cancel window 3 -> 9
    ('pl_266FC0', 'pl_escape_set', [
        ('arg0->unk_1AA[1] = 3;\n        arg0->unk_1DA[0] = 3;',
         'arg0->unk_1AA[1] = 9;\n        arg0->unk_1DA[0] = 9;')], ROLL_CANCEL),
    # 0x27453C: cave 0x37D300 first
    ('pl_266FC0', 'pl_special_set', [
        ('    temp_a2 = arg0->slot;', '    pro_roll_cancel(arg0);\n    temp_a2 = arg0->slot;')], ''),
    # 0x2745FC: cave 0x37D300 first
    ('pl_266FC0', 'pl_super_set', [
        ('    temp_a2 = wk->slot;', '    pro_roll_cancel(wk);\n    temp_a2 = wk->slot;')], ''),
    # 0x2741C0, 0x27428C: tap-parry window + 7 (was + 5)
    ('pl_266FC0', 'blocking_ck', [
        ('wk->unk_1B9[4] = temp_a3 + 5;', 'wk->unk_1B9[4] = temp_a3 + 7;'),
        ('wk->unk_1B9[5] = temp_a3_2 + 5;', 'wk->unk_1B9[5] = temp_a3_2 + 7;')], ''),
    # 0x26799C, 0x2679E4: the flags swap, so P (unk_1EA[1]) gets x90 and K (unk_1EA[2]) x80
    ('pl_266FC0', 'gc_init', [
        ('if (wk->unk_1EA[1] == 1) {', 'if (wk->unk_1EA[2] == 1) {'),
        ('if (wk->unk_1EA[2] == 1) {', 'if (wk->unk_1EA[1] == 1) {')], ''),
    # jump table anon_4403 0x3D0068: GROOVE_P of the unk_1EE[2] switch takes the "= 1" arm (0x273C04)
    ('pl_266FC0', 'pl_ism_set', [
        ('    case GROOVE_P:\n        wk->unk_1EE[2] = 0;', '    case GROOVE_P:\n        wk->unk_1EE[2] = 1;')], ''),
    # 0x2987BC: after an air attack (routine_2 3) refused only while unk_1CD is 0 (was: while step is 3)
    ('pl_2960A0', 'pl_oricom_ok_ck', [
        ('((temp_a1 == 3) && (M2C_FIELD(arg0, s8 *, 7) == 3))',
         '((temp_a1 == 3) && (M2C_FIELD(arg0, u8 *, 0x1CD) == 0))')], ''),
    # 0x14BA10 -> cave 0x37D380: -5% for BAL SAG BLA CAM, +5% for KSK ZAN MAK EAG VIC. The +5% path returns with
    # a0 = sign bit and v1 = the result, so the caller's `bne a0, v1` skips the -5% (Vice too; PCSX2 2026-12-04:
    # 350 -> 367). The two only meet when the result is 0, where -5% changes nothing.
    ('dm', 'atck_calc', [
        ('    if (wk->char_id == CHAR_BAL) dm_buff = dm_buff * 95 / 100;',
         '    switch (wk->char_id) {\n'
         '    case CHAR_BAL: case CHAR_SAG: case CHAR_BLA: case CHAR_CAM:\n'
         '        dm_buff = dm_buff * 95 / 100;\n'
         '        break;\n'
         '    case CHAR_KSK: case CHAR_ZAN: case CHAR_MAK: case CHAR_EAG: case CHAR_VIC:\n'
         '        dm_buff = dm_buff * 105 / 100;\n'
         '        break;\n'
         '    }')], ''),
    # 0x14ADCC: last case, equal pos_x takes the attacker's dir (vanilla: 1)
    ('dm', 'shock_set', [
        ('    var_v1 = 1;\n    if (atk->pos_x > def->pos_x) {',
         '    if (atk->pos_x == def->pos_x) {\n'
         '        def->hit_dir = (u8)atk->dir;\n'
         '        return;\n'
         '    }\n'
         '    var_v1 = 1;\n    if (atk->pos_x > def->pos_x) {')], ''),
    # 0x14C970 -> cave 0x37D5B0, 0x14C9B8 -> cave 0x37D5E0: P1 in the corner keeps it while down (step 4/5, >= 4)
    ('dm', 'oshi_move', [
        ('if (player_work[0].dir == 1) {',
         'if (player_work[0].dir == 1 || player_work[0].step == 4 || player_work[0].step == 5) {'),
        ('if (player_work[0].dir == 0) {',
         'if (player_work[0].dir == 0 || (u32)player_work[0].step >= 4) {')], ''),
    # 0x14DC64 -> cave 0x37D580: K defence cut also with no MAX and sp_gauge > 14
    ('dm', 'dm_die_ck', [
        ('if (def->groove == GROOVE_K && def->max_timer) {',
         'if (def->groove == GROOVE_K && (def->max_timer || (u32)def->sp_gauge > 14)) {')], ''),
    # 0x16F31C: the FINEST KO voices swap
    ('dm09_16EC20', 'dm09_spko_set', [
        ('CpSnd_na_vo_Req(0x86, 8);', 'CpSnd_na_vo_Req(0x85, 8);'),
        ('CpSnd_na_vo_Req(0x85, 8);', 'CpSnd_na_vo_Req(0x86, 8);')], ''),
    # 0x2BD488, 0x2BD4AC, 0x2BD4D0: Sagat, Rugal and God Rugal keep their move-name calls
    ('pl_2BD270', 'CpSnd_pl_vo_Req', [
        ('        if (wk->char_id == CHAR_SAG && (arg1 & 0x3F) == 0x1E) {\n            arg1 = 10;\n        }\n', ''),
        ('        if (wk->char_id == CHAR_RUG && (arg1 & 0x3F) == 0x1A) {\n            arg1 = 10;\n        }\n', ''),
        ('        if (wk->char_id == CHAR_GOD && (arg1 & 0x3F) == 0x1A) {\n            arg1 = 10;\n        }\n', '')], ''),
]


class Stale(Exception):
    pass


def replace_all(body, changes, where):
    """Apply every (old, new) to body at once; each old must occur exactly once and none may overlap."""
    spans = []
    for old, new in changes:
        n = body.count(old)
        if n != 1:
            raise Stale('%s: %r found %d times' % (where, old, n))
        i = body.index(old)
        spans.append((i, i + len(old), new))
    spans.sort()
    for a, b in zip(spans, spans[1:]):
        if a[1] > b[0]:
            raise Stale('%s: changes overlap' % where)
    out, pos = [], 0
    for i, j, new in spans:
        out.append(body[pos:i])
        out.append(new)
        pos = j
    out.append(body[pos:])
    return ''.join(out)
