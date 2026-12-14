/* A test extension for core/test_e2e.py: it asks for the unmount notice and logs the first, so the test can see
 * that hook_unmount runs as disk mode unmounts the data volume. Not part of a release. */

#include "rainbos.h"

static const struct rainbos_api *rb;
static unsigned notices;

static void unmounting(void)
{
    if (!notices++)
        rb->log("unmount: the data volume is unmounting");
}

void rainbos_init(const struct rainbos_api *api)
{
    rb = api;
    if (!api->on_unmount(unmounting))
        api->log("unmount: asked for the unmount notice");
}
