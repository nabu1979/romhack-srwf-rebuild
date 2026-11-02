/* Stage22 defaults. The media builder verifies overrides against the linked
 * BGM image; adding score data can move BSS without moving executable code. */
#ifndef F_BGM_STATUS
#define F_BGM_STATUS 0x8057a720u
#endif
#ifndef F_BGM_MAIN_TICKS
#define F_BGM_MAIN_TICKS 0x8057db40u
#endif
#ifndef F_BGM_DISPATCH
#define F_BGM_DISPATCH 0x80210744u
#endif
#ifndef F_BGM_SET_BOUND
#define F_BGM_SET_BOUND 0x8020ff90u
#endif
#ifndef F_BGM_ENTER
#define F_BGM_ENTER 0x80211e80u
#endif
#ifndef F_BGM_LEAVE
#define F_BGM_LEAVE 0x80211eb0u
#endif
#ifndef F_BGM_DRAIN
#define F_BGM_DRAIN 0x80211b68u
#endif
