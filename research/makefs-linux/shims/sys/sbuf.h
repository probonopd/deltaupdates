/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Simon Peter
 *
 * The few sbuf(9) functions makefs uses.
 */
#pragma once
#include <sys/types.h>
struct sbuf { char *b; size_t n, c; };
struct sbuf *sbuf_new_auto(void);
int sbuf_bcat(struct sbuf *, const void *, size_t);
int sbuf_cat(struct sbuf *, const char *);
int sbuf_putc(struct sbuf *, int);
int sbuf_finish(struct sbuf *);
char *sbuf_data(struct sbuf *);
ssize_t sbuf_len(struct sbuf *);
void sbuf_delete(struct sbuf *);
