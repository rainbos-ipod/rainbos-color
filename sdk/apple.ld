/* The RainbOS Color symbol file: Apple's RetailOS 1.2.1 functions and the named hook sites on the iPod 4G Color and
 * Photo, by address in the code alias at 0, where osos runs. Names and addresses only, never Apple's bytes. It is a
 * linker script, so the core and extensions bind to it directly.
 *
 * Every entry is rainbos-4g's entry of the same name, moved to its place in 1.2.1 by ticket 0178's address map
 * (docs/research/4g-color-core-address-map.md, which gives how each was found and checked). The arguments, registers
 * and meaning are rainbos-4g's apple.ld's unless the note says what changed; each note gives the 3.1.1 address.
 *
 * Left out, because 1.2.1 has no counterpart: apple_heap_free (1.2.1's allocator is a pool object, see
 * core/core.c). Left out until an extension's port maps them: the entries rainbos-4g added after ticket 0178, such
 * as apple_mkdir, apple_list_view, apple_preferences, apple_interface, apple_volume_set, the codec, EQ filter and
 * fast-RAM words and the script offsets of Rating, show notes and Hold Menu. */

apple_current_volume       = 0xbc488; /* 3.1.1 0xa2b60; 1.2.1 returns 0, a volume index: `mov r0, #0; mov pc, lr` */
apple_open                 = 0xbc9d8; /* 3.1.1 0xa33d4; rewritten file layer; same (vol, path, mode) at the call
                                       * sites. Mode 2 opens for writing and creates a missing file, but unlike
                                       * 3.1.1 it does not truncate: delete the file first with apple_delete. Mode 4
                                       * appends. */
apple_read                 = 0xbcb14; /* 3.1.1 0xa34a8; rewritten file layer */
apple_write                = 0xbcc78; /* 3.1.1 0xa38e4; rewritten file layer */
apple_close                = 0xbc008; /* 3.1.1 0xa2188; rewritten file layer */
apple_delete               = 0xbc2d4; /* (vol, path) -> 0, or a negative error: deletes a file. Not in rainbos-4g's
                                       * apple.ld; found in ticket 0234, called by Apple from 0xa88b0 */
apple_opendir              = 0xbcbe8; /* 3.1.1 0xa3790; rewritten file layer */
apple_readdir              = 0xbc374; /* 3.1.1 0xa2970; rewritten file layer */
apple_closedir             = 0xbc41c; /* 3.1.1 0xa2a90; rewritten file layer */
apple_resource             = 0x7a34c; /* 3.1.1 0x72a88 */
apple_alloc                = 0x101354; /* 3.1.1 0xd97b8; a different allocator: tail-calls `0xb21d4(pool, bytes, flags)`
                                        * with the pool at `[0x1054f1ec]`; still `(bytes, 2)` */
apple_free                 = 0x1015f8; /* 3.1.1 0xd9a50; same shape as 3.1.1 */
apple_new_function         = 0x1724e0; /* 3.1.1 0x12e894 */
apple_store_ref            = 0x116428; /* 3.1.1 0xe7658 */
apple_find_global          = 0xa9e0c; /* 3.1.1 0x94bd0 */
apple_call                 = 0x171cb4; /* 3.1.1 0x12e068 */
apple_title_save           = 0xa690; /* 3.1.1 0x1ba10 */
apple_title                = 0xa4c8; /* 3.1.1 0x1b848 */
apple_clear_key            = 0xa660; /* 3.1.1 0x1b9e0 */
apple_on_key               = 0xa5e4; /* 3.1.1 0x1b964 */
apple_on_enter             = 0xa5a4; /* 3.1.1 0x1b924 */
apple_on_return            = 0xa71c; /* 3.1.1 0x1ba9c */
apple_list_header          = 0xa758; /* 3.1.1 0x1bad8 */
apple_artists_count        = 0x10ac10; /* 3.1.1 0xe0498 */
apple_browse_mode          = 0x10debc; /* 3.1.1 0xe2dac */
apple_read_string_element  = 0xd4c30; /* 3.1.1 0xb8880; frame 4 bytes larger */
apple_pool_text            = 0x7fe4c; /* 3.1.1 0x76c90 */
apple_hold_pools           = 0xaf294; /* 3.1.1 0x98b48 */
apple_release_pools        = 0x109f54; /* 3.1.1 0xdfa74 */
apple_browse_list          = 0x6ff00; /* 3.1.1 0x6bdac; `ldrb r1, [r0, #0xab6]`, was `#0xab5` */
apple_browse_node          = 0x74ad4; /* 3.1.1 0x6e4ac */
apple_browse_keep          = 0x489dc; /* 3.1.1 0x4e028 */
apple_record_artist        = 0x81c34; /* 3.1.1 0x78604 */
site_about_version_counted = 0x7f730; /* 3.1.1 0x766d4 */
site_parse_start           = 0xf7e9c; /* 3.1.1 0xd31b4 */
site_import_skip           = 0xd20f4; /* 3.1.1 0xb6ec4 */
site_artist_row_name       = 0x74c34; /* 3.1.1 0x6e60c */
site_artist_count          = 0x78ad0; /* 3.1.1 0x71598 */
site_artist_choose         = 0xe5a08; /* 3.1.1 0xc55b0 */
site_keep_artist           = 0x48a7c; /* 3.1.1 0x4e0c8 */
site_shuffle_albums        = 0xf4060; /* 3.1.1 0xd0b30 */
site_eq_presets_made       = 0xadc00; /* 3.1.1 0x98134; the library's flag moved from `+0xbc2` to `+0xbd2`; its preset
                                       * list likely `+0xbcc`, unchecked */
apple_eq_preset_add        = 0xd7970; /* 3.1.1 0xbaa5c */
apple_eq_preset_find       = 0x66188; /* 3.1.1 0x64504 */
apple_eq_preset_choose     = 0xe61e8; /* 3.1.1 0xc5cf0 */
apple_list_row             = 0xa3d8; /* 3.1.1 0x1b758 */
apple_view_find            = 0x5ce10; /* 3.1.1 0x5d4e4 */
apple_list_select          = 0xe6610; /* 3.1.1 0xc60ac */
site_list_wheel            = 0x91f44; /* 3.1.1 0x86700 */
apple_list_event           = 0x8c288; /* 3.1.1 0x8150c */
apple_list_draw            = 0x5c3f0; /* 3.1.1 0x5cdc4 */
apple_list_to_top          = 0xc526c; /* 3.1.1 0xab52c */
apple_view_invalidate      = 0xa50fc; /* 3.1.1 0x9107c */
apple_view_shown           = 0x11083c; /* 3.1.1 0xe3ddc */
apple_wheel_click          = 0x64164; /* 3.1.1 0x625f4 */
apple_ms                   = 0x703a0; /* 3.1.1 0x6c218 */
apple_timer_init           = 0x9e7c8; /* 3.1.1 0x8bddc */
apple_timer_period         = 0xf1098; /* 3.1.1 0xcdd84 */
apple_timer_start          = 0xf7708; /* 3.1.1 0xd2bd0 */
apple_timer_stop           = 0xf8d00; /* 3.1.1 0xd3aa0 */
apple_gc_clip              = 0xeb2a4; /* 3.1.1 0xc9c2c */
apple_gc_new               = 0x12aa8c; /* 3.1.1 0xf745c */
apple_gc_view              = 0x69a38; /* 3.1.1 0x66efc */
apple_gc_colour            = 0xecba8; /* 3.1.1 0xcac3c */
apple_gc_fill              = 0xbddf4; /* 3.1.1 0xa4a38; passes the gc's colour bytes at `+0x10` and `+0x11` straight on;
                                       * 3.1.1 converts through `0x6ca94` first */
apple_gc_done              = 0x138608; /* 3.1.1 0x102318 */
apple_seek                 = 0xbcb88; /* 3.1.1 0xa3588; rewritten file layer */
apple_copybits             = 0xfe8bc; /* 3.1.1 0xd6f6c; same arguments; frame 8 bytes larger */
site_np_string             = 0x7cf2c; /* 3.1.1 0x7492c; push is `{r4-sl, lr}`; IDs it answers moved, see resource IDs */
site_view_draw             = 0x5c384; /* 3.1.1 0x5cd58 */
site_text_drawn            = 0x5aa7c; /* 3.1.1 0x5bac0; the text view's byte at `+0xd4` is at `+0x1a0`; its gc at
                                       * `+0x6c`, not `+0x68` */
site_event                 = 0x86e24; /* 3.1.1 0x7cdf0 */
apple_ring_empty           = 0x1703b4; /* 3.1.1 0x12c970 */
apple_engine_wait          = 0x16c600; /* 3.1.1 0x129614 */
apple_ring_count           = 0x164184; /* 3.1.1 0x12354c */
apple_request_position     = 0x104580; /* 3.1.1 0xdc944 */
site_gl_request            = 0x9bab4; /* 3.1.1 0x89d80 */
site_gl_tick               = 0x8bd20; /* 3.1.1 0x81050 */
site_gl_prefs_save         = 0xc14c4; /* 3.1.1 0xa79e8; flag at `+0xb60`, was `+0xb50` */
site_gl_eof_drain          = 0x151f24; /* 3.1.1 0x116eac; queue offset `0x2e80` now a literal */
site_gl_tx_mode            = 0x164cc4; /* 3.1.1 0x123f9c */
site_gl_command            = 0x1517c4; /* 3.1.1 0x116774; `ldrb r0, [r4, #0x318]`; the engine's fields moved by 4 */
site_gl_play_stop          = 0x151ea4; /* 3.1.1 0x116e30; running flag at `+0x944` */
site_gl_output_mode        = 0x151034; /* 3.1.1 0x116000; `ldr r0, [r4, #0xe84]` */
site_gl_ring_setup         = 0x19754c; /* 3.1.1 0x14ceec */
site_gl_track_start        = 0x1514b4; /* 3.1.1 0x116480 */
site_gl_track_started      = 0x1514c0; /* 3.1.1 0x11648c; `str sl, [r8, #0x944]`, was `str r0, [r8, #0x940]` */
site_gl_other_decoder      = 0x150fa0; /* 3.1.1 0x115f60; `ldr r0, [r4, #0xe84]` */
site_gl_wav_short          = 0x49fd8; /* 3.1.1 0x4f0d0 */
site_gl_worker_dsp         = 0x1a7040; /* 3.1.1 0x15a8c4 */
site_gl_worker_bytes       = 0x1a7048; /* 3.1.1 0x15a8cc */
site_gl_mp3_open           = 0x1031c4; /* 3.1.1 0xdb594 */
site_gl_aac_open           = 0x103aa8; /* 3.1.1 0xdbe78 */
site_gl_import             = 0xd1b6c; /* 3.1.1 0xb693c */
site_import_tracks         = 0xd1978; /* 3.1.1 0xb6748 */
site_import_kind           = 0xd1e44; /* 3.1.1 0xb6c14 */
apple_browse_nth           = 0x74a28; /* 3.1.1 0x6e400 */
apple_file_tell            = 0x2d384; /* 3.1.1 0x39d90 */
apple_text_width           = 0xffd48; /* 3.1.1 0xd82a4 */
site_append                = 0x409fc; /* 3.1.1 0x47ea4 */
apple_hold_add             = 0xcc57c; /* 3.1.1 0xb1cd4 */
apple_append               = 0x409fc; /* 3.1.1 0x47ea4 */
apple_add_row              = 0x3fcf8; /* 3.1.1 0x472f0 */
apple_add_all              = 0x416bc; /* 3.1.1 0x48878 */
apple_count_all            = 0x48830; /* 3.1.1 0x4de7c */
apple_play_order           = 0x82a48; /* 3.1.1 0x79418 */
apple_remove               = 0x4d4e8; /* 3.1.1 0x515e0 */
apple_list_build_order     = 0x2de14; /* 3.1.1 0x3a768 */
apple_list_resolve_order   = 0xb2f28; /* 3.1.1 0x9afbc */
apple_list_valid           = 0xc3fcc; /* 3.1.1 0xaa4f4 */
apple_list_free_cache      = 0x4fee4; /* 3.1.1 0x53a4c */
apple_chapter_count        = 0x3177c; /* 3.1.1 0x3d67c */
apple_chapter_start        = 0x31738; /* 3.1.1 0x3d638 */
apple_chapter_name         = 0x31298; /* 3.1.1 0x3d198 */
apple_play_row             = 0xc12f8; /* 3.1.1 0xa781c */
apple_play_seek            = 0xc36ec; /* 3.1.1 0xa9c14 */
site_np_counter            = 0x7d550; /* 3.1.1 0x74f0c */
site_np_elapsed            = 0x7d4bc; /* 3.1.1 0x74e74; the frame is 4 bytes smaller: `sp + 0x1f8` for 3.1.1's
                                       * `0x1fc` */
apple_audio_chapters       = 0xc1b8c; /* 3.1.1 0xa80ac; same tests (`-0x31`, `-3`, `+0x2ac`); calls `0xc1d4c` where
                                       * 3.1.1 branches to `0xdc728` */
apple_audio_chapter        = 0xc1c8c; /* 3.1.1 0xa81a8 */
site_notes_title           = 0x799c0; /* 3.1.1 0x72400 */
site_notes_length          = 0x7986c; /* 3.1.1 0x722b0 */
site_notes_text            = 0x79918; /* 3.1.1 0x72358 */
site_music_tick            = 0xf5b7c; /* 3.1.1 0xd1c58; `ldrb r0, [r4, #0x924]`; the browse object is in r5, not r4 */

/* Words, not functions. */
apple_script_scope         = 0x105b5da0; /* 3.1.1 0x1041bab4: the scope apple_find_global and apple_call take */
apple_list_vtable          = 0x191ec;    /* 3.1.1 0x29030: the list view's vtable; 50 of its first 64 words agree */

/* Ticket 0236: the playback extensions, Gapless, Custom EQ, Crossfeed, Mono Audio and Volume Limit. Each is
   rainbos-4g's entry of the same name, found from the 3.1.1 code that names it: the code around each compared side by
   side with capstone, and every reference counted. Offsets inside Apple's objects that moved are the extensions'
   own, behind RAINBOS_MODEL_IPOD_4G_COLOR, which rainbos-tools' build_ext.py defines. */
apple_preferences          = 0x1054eaa0; /* 3.1.1 0x103c99a8: a word, the preferences object, whose + 4 is the audio
                                          * object; its 17 loads are at the same places as 3.1.1's 17 */
apple_ring_setup_from_track = 0x151440; /* 3.1.1 0x11640c: 0x1974c8's return address in the track set-up,
                                          * the caller site_gl_ring_setup finds at [sp, #28] */
/* Custom EQ. 0x19eff0 (3.1.1's 0x154074) stores the default filter table, 0x10532910, in the table word, and the
   second, 0x105331a8, when 0x14714c says so, as on the 4G; in rainbow-emu the Color's table word holds the second
   and the count 55, with record 0 empty, as 3.1.1's. */
apple_eq_filters           = 0x105331a8; /* 3.1.1 0x10392e74 */
apple_eq_filter_count      = 0x1053290c; /* 3.1.1 0x103925d8 */
apple_eq_filter_table      = 0x105b556c; /* 3.1.1 0x1041b5b8 */
/* Volume Limit. 1.2.1 holds two codec drivers' register writes side by side: 0x1af130 is 3.1.1's 0x160478 for the
   WM8975, the same instructions and fields, with 30 callers; 0x1af0b0, with 24, keeps 0x3a registers at + 0x74 for
   another codec. rainbow-emu's Color answers as a WM8975 at I2C 0x1a, as Rockbox drives the 4G and the Color alike. */
apple_interface            = 0x105b9134; /* 3.1.1 0x1041f138: a word, the interface object, whose + 0x18 is the
                                          * preferences object and + 0x184c the bar's ceiling, as 3.1.1's (0xa02e8) */
apple_codec_hp_cache       = 0x10530586; /* 3.1.1 0x1039052e: the halfword 0x19a454 mode 2 (3.1.1's 0x14fae0) keeps */
site_codec_write           = 0x1af134; /* 3.1.1 0x16047c: 0x1af130(driver, register, value) has pushed; mov r5, r0 */
site_reset_all_settings    = 0xddf0c;  /* 3.1.1 0xbec8c: 0xddf08, the native behind Reset All Settings, has pushed;
                                        * its one reference is the native table at image 0x29b4f8. The preferences
                                        * reset 0xdd55c clears + 8 on, its last flag at + 0xb54, so not the ceiling,
                                        * which 1.2.1 keeps at + 0xb58; mov r4, r0 */
apple_volume_set           = 0xc3808;  /* 3.1.1 0xa9d30: 0xc3828, then 0x10cf1c */

/* Ticket 0237: the browsing extensions, Up Next, Album Artists, Album Mix, Chapters, Lyrics, Quick Scroll, Long Names
   and Hold Menu. Script IDs under rainbos-4g's names (ticket 0231's block there), each 1.2.1 function paired with
   3.1.1's in TCmd 0x2380 by header and bytecode, its pushes renumbered as the address map's script IDs are; each
   note gives 3.1.1's number. */
apple_global_controller      = 0xba0;  /* 0x99d, the screen controller */
apple_global_list            = 0xba1;  /* 0x99e, the list */
apple_global_browse          = 0xbb1;  /* 0x9ad, the browse object */
apple_function_default_keys  = 0x946;  /* 0x79e, restores Play/Pause's default keys */
apple_function_push          = 0x8ec;  /* 0x74a, (screen) pushes a screen */
apple_function_back          = 0x8e6;  /* 0x744, Menu's back */
apple_function_artists       = 0x9eb;  /* 0x83a, Music > Artists, the item's action */
apple_function_artists_click = 0x9ee;  /* 0x83d, Artists' handler for (3, 0x6f) */
apple_function_artists_2_6f  = 0x9ef;  /* 0x83e, Artists' handler for (2, 0x6f) */
apple_function_artists_3_10  = 0x9f0;  /* 0x83f, Artists' handler for (3, 0x10) */
apple_function_audiobooks    = 0x9bf;  /* 0x812, Music > Audiobooks, the item's action */
apple_function_now_playing   = 0x986;  /* 0x7dc, opens Now Playing */
apple_function_time_bar      = 0x999;  /* 0x7ee, Now Playing's time bar; 158 bytes of code against 144 */
apple_function_show_notes    = 0xa04;  /* 0x853, the podcast's step to the show notes */
apple_function_notes_screen  = 0xa05;  /* 0x854, the show notes screen, view 0x330a (3.1.1's 0x3309) */
apple_function_notes_select  = 0xa06;  /* 0x855, the show notes' Select and idle timer */
apple_member_podcast_test    = 0x141;  /* 0x139, the browse object's member: is a podcast playing */
/* Hold Menu: script 2120, function 0x9f9, its code-length half-word and first 14 code bytes from here, and the IDs
   its code names. */
apple_script_hold_menu = 0x275cb0;     /* 0x1bb168 */
apple_global_hold      = 0xbb0;        /* 0x9ac, the hold handler's object */
apple_member_backlight = 0xd1;         /* 0xcd, its backlight toggle */
apple_function_quiet   = 0x8ee;        /* 0x74c, script 1868 */
apple_function_home    = 0x8e3;        /* 0x73f, script 1855 */
/* Lyrics' script words, each at the same place in its function as on 3.1.1: 0x9a8 (0x7fb) + 68, 0xa06 (0x855)
   + 26 and + 30, 0xa07 (0x856) + 32 and + 36. */
apple_script_rating_done = 0x27425c;      /* 0x1b9818 */
apple_script_notes_test = 0x27611c;       /* 0x1bb5d4 */
apple_script_notes_test_next = 0x276120;  /* 0x1bb5d8 */
apple_script_notes_timer = 0x276184;      /* 0x1bb63c */
apple_script_notes_timer_next = 0x276188; /* 0x1bb640 */
/* Resource IDs the browsing extensions name (rainbos-4g's ticket 0231 block), found in ticket 0237's runs: the
   Music menu (ticket 0234), Apple's list screens as the core's list.c opens them, and the title and header that
   Artists' action names (apple_title and apple_list_header's arguments). */
apple_menu_music       = 0x2618;  /* 0x25ee */
apple_view_artists     = 0x263d;  /* 0x2610 */
apple_view_albums      = 0x263c;  /* 0x260f */
apple_view_genres      = 0x263f;  /* 0x2612; by the others' +0x2d, not opened in a run */
apple_view_playlists   = 0x263a;  /* 0x260d; by the others' +0x2d, not opened in a run */
apple_view_list_header = 0x264a;  /* 0x261d */
apple_view_title       = 0x264c;  /* 0x261f */
apple_string_np_counter    = 0x332a;  /* 0x3326, Now Playing's counter, "3 of 12" (address map) */
apple_string_notes_title   = 0x5581;  /* 0x5001, the show notes' title (address map: the provider 0x7d7c4) */
apple_string_notes_length  = 0x5582;  /* 0x5002, its length */
apple_string_notes_text    = 0x5584;  /* 0x5004, its description */

/* Ticket 0259: Long Names. 1.2.1 has no counterpart of 3.1.1's two sites (address map), so these are new sites under
   the same names, with other registers; long-names/long_names.c handles them behind RAINBOS_MODEL_IPOD_4G_COLOR. A
   scrolling text view, class 0x3180, keeps 3.1.1's words 0xd0 further on: its step interval at + 0x1b0, start pause
   + 0x1b4, step + 0x1b8, offset (0 or less) + 0x1bc, text's width + 0x1c0, that plus the gap + 0x1c4, the gap
   + 0x1c8, and at + 0x1f4 the byte that asks for a pause before the next step. */
apple_view_frame     = 0xaec48;  /* 3.1.1 0x9868c: (view, frame) writes the view's frame, {top, left, bottom, right} */
site_marquee_stepped = 0xe44c0;  /* 0xe44b0, the step (3.1.1's 0xc42e8, with no frame, no partway pause and no test
                                    for the end), has stepped and stored the offset: r0 the view, r1 the offset; it
                                    next puts the offset back to 0 and sets the pause byte if the name and gap have
                                    gone by; ldr r2, [r0, #0x1c4] */
site_marquee_pause   = 0xf73d8;  /* 0xf7388 (3.1.1's 0xd2a78) times a pause with the start pause as it is, whatever
                                    the offset, and loads it next: r4 the view, its frame at sp + 4;
                                    ldr r1, [r4, #0x1b4] */
