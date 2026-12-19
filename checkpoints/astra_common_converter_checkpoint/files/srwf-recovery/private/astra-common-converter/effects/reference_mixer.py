"""Derive isolated-reference mixer barriers from image + explicit host commands.
No rendering, patching or mutation. Avoid Mio's fixed six-word barrier for new
records whose mixer return5 differs. Full-game mixer history is not inferred.
"""
import hashlib,struct
from effect_routing import mixer_after_host

def expected_words(contract,image):
    if len(image)!=524288:raise ValueError('source image size')
    tone_names={0:'tone_bank0',2:'common_se_tone_bank2'}
    copies={x['name']:x for x in contract['copies']}
    table=None;selected=None;overrides=[]
    for row in contract['commands_initial']:
        c=bytes.fromhex(row['hex'])
        if len(c)!=16:raise ValueError('source command shape')
        if c[0]==0x87:
            bank,index=c[2],c[3]
            if bank not in tone_names or tone_names[bank]not in copies:raise ValueError('unavailable selected mixer bank')
            item=copies[tone_names[bank]];tone=image[item['address']:item['address']+item['bytes']]
            if hashlib.sha256(tone).hexdigest()!=item['sha256']:raise ValueError('source tone differs from contract')
            mix,vel=struct.unpack_from('>2H',tone)
            if (vel-mix)%18 or not 0<=index<(vel-mix)//18:raise ValueError('source mixer table')
            table=list(tone[mix+18*index:mix+18*(index+1)]);selected=[bank,index];overrides=[]
        elif c[0]==0x88:
            if table is None:raise ValueError('mixer override before explicit bank selection')
            table=mixer_after_host(table,[(c[2],c[3])]);overrides.append([c[2],c[3]])
    if table is None:raise ValueError('no explicit source mixer selection')
    return dict(words=table,selected_bank_and_table=selected,subsequent_host_overrides=overrides,
                scope='Only the given isolated-source initialization contract; not arbitrary full-game mixer history.')
