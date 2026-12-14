/* A test extension for core/test_e2e.py, after rainbos-4g's research/0035-menu-function: Music > Composers runs an
 * extension function. It registers one function, points the Composers item's action word at its ID with patch_word,
 * and logs the first calls to RainbOS\load.txt. Not part of a release. */

#include "rainbos.h"

/* The action word of Composers, the eighth item of 1.2.1's Music menu, Menu 0x2618 at image offset 0x26b048: 4
 * bytes of count, 40 bytes an item, the action at + 12. It names script function 0x9d2, 3.1.1's 0x824. */
#define COMPOSERS_ACTION (0x26b048 + 4 + 7 * 40 + 12)
#define COMPOSERS_FUNCTION 0x9d2
#define LOGGED_CALLS 3

static const struct rainbos_api *rb;
static unsigned calls;

static int choose(rainbos_u32 receiver, rainbos_u32 nargs, rainbos_u32 *argv, rainbos_u32 *result)
{
    (void)receiver, (void)nargs, (void)argv, (void)result;
    if (++calls <= LOGGED_CALLS)
        rb->log("menu: Composers chosen, the extension function ran");
    return 1;
}

void rainbos_init(const struct rainbos_api *api)
{
    unsigned id = api->register_function(choose);
    rb = api;
    if (!id || api->patch_word(COMPOSERS_ACTION, RAINBOS_TAG_ID(COMPOSERS_FUNCTION), RAINBOS_TAG_ID(id)))
        return;
    api->log("menu: Composers runs an extension function");
}
