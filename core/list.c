/* Extension lists and Options, API 1.3 and 1.8, are not on the 4G Color yet. RainbOS 4G's list.c shows an
 * extension's list on Apple's browse list screens; on 1.2.1 several of the IDs it needs are not found yet: the
 * browse screens' view IDs, the title element and the browse object's count fields (the address map's "not found"
 * rows). The browsing extensions' port, ticket 0237, brings them. Until then open_list and add_option return -1, as
 * the API allows when Apple's screen objects are not there, and the core's own list functions do nothing. */

#include "rainbos.h"
#include "list.h"

typedef unsigned int u32;

static int none(u32 receiver, u32 nargs, u32 *argv, u32 *result)
{
    (void)receiver, (void)nargs, (void)argv, (void)result;
    return 1;
}

const rainbos_function list_functions[LIST_FUNCTIONS] = {none, none, none, none};

void list_install(void) {}

int list_open(const struct rainbos_list *list)
{
    (void)list;
    return -1;
}

void list_redraw(unsigned row) { (void)row; }

void list_close(void) {}

int list_add_option(unsigned order, const struct rainbos_option *option)
{
    (void)order, (void)option;
    return -1;
}

void list_options_title(unsigned title) { (void)title; }

void list_left(void) {}
