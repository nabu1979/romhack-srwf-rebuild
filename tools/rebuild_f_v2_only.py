"""Specialize the F resident player; preserve V2 stop/ownership checks verbatim.

This removes the unused prototype player, not the game's native SEQ/VAB driver.
The shared private headers retain their layout for the rest of the runtime.
"""


def replace(source, before, after):
    if source.count(before) != 1:
        raise ValueError('unexpected source shape: ' + before[:100])
    return source.replace(before, after)


def generate(source):
    result = {}
    entry = source('common_entry.c')
    begin = entry.index('static int legacy_start(')
    end = entry.index('static int unbind(', begin)
    entry = entry[:begin] + entry[end:]
    entry = replace(entry, '{0,legacy_start,legacy_step,legacy_stop,unbind,retain_bank}',
                    '{.unbind=unbind,.close=retain_bank}')
    result['common_entry.c'] = entry

    player = source('layer_player.c')
    player = replace(player, '||!o.legacy_start||!o.legacy_step||!o.legacy_stop', '')
    # lp2_start/callback own all F playback. The old prepare/start/step family
    # must have no callers; the final link deliberately fails if one remains.
    begin = player.index('static int prepare(')
    end = player.index('int lp_pause(', begin)
    player = player[:begin] + player[end:]
    begin = player.index('int lp_step(')
    end = player.index('int lp_stop(', begin)
    player = player[:begin] + player[end:]
    player = player[:player.index('\nint lp_start(')]
    player = replace(player,
        '  if(p->selected.song->kind==SR_LEGACY_V1){if(p->ops.legacy_stop(p->ops.context,g)){p->fault=1;return LP_FAILED;}}\n  else {',
        '  {')
    # Fail closed before invoking callbacks if a foreign/corrupt selection
    # somehow reaches this F-only player; never release its ownership blindly.
    player = replace(player,
        'int lp_stop(struct lp_player*p,uint32_t g){int r;unsigned i;\n if(!p||!p->selected.pinned||g!=p->selected.generation)return LP_STALE;',
        'int lp_stop(struct lp_player*p,uint32_t g){int r;unsigned i;\n if(!p||!p->selected.pinned||g!=p->selected.generation)return LP_STALE;\n if(!p->selected.song||p->selected.song->kind!=SR_LAYER_V2||!p->native)return LP_INVALID;')
    result['layer_player.c'] = player

    result['common_player_v2.c'] = replace(source('common_player_v2.c'),
        '||!ops.legacy_start||!ops.legacy_step||!ops.legacy_stop', '')
    bank = source('resident_bank.c')
    bank = replace(bank, ' if(s->kind==SR_LEGACY_V1)return !a&&!e->source_metadata&&!e->source_tables;\n', '')
    bank = replace(bank, ' if(t->policy==SR_RESIDENT_LEGACY_PROFILE)return !e->source_metadata&&!e->source_tables;\n', '')
    bank = replace(bank, '(policy!=SR_RESIDENT_LEGACY_PROFILE&&policy!=SR_RESIDENT_SOURCE_PROFILE_V2)',
                   'policy!=SR_RESIDENT_SOURCE_PROFILE_V2')
    bank = replace(bank, ' /* Preserve old bank validator semantics for legacy-profile policy exactly. */\n if(policy==SR_RESIDENT_LEGACY_PROFILE&&sr_validate(b))goto done;\n', '')
    result['resident_bank.c'] = bank
    return result
