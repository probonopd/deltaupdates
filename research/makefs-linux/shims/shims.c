/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Simon Peter
 *
 * Functions makefs needs that glibc and libbsd do not have, and empty stand-ins
 * for what is left out: only UFS images from a directory or manifest can be
 * written, user and group names are not looked up.
 */
#include <sys/sbuf.h>

#include "makefs.h"
#include "mtree.h"

struct sbuf *sbuf_new_auto(void) { return calloc(1, sizeof(struct sbuf)); }

int
sbuf_bcat(struct sbuf *s, const void *p, size_t l)
{
	if (s->n + l + 1 > s->c) {
		s->c = (s->n + l + 1) * 2;
		if ((s->b = realloc(s->b, s->c)) == NULL)
			err(1, "realloc");
	}
	memcpy(s->b + s->n, p, l);
	s->n += l;
	s->b[s->n] = 0;
	return 0;
}

int sbuf_cat(struct sbuf *s, const char *p) { return sbuf_bcat(s, p, strlen(p)); }
int sbuf_putc(struct sbuf *s, int c) { char x = c; return sbuf_bcat(s, &x, 1); }
int sbuf_finish(struct sbuf *s) { (void)s; return 0; }
char *sbuf_data(struct sbuf *s) { return s->b; }
ssize_t sbuf_len(struct sbuf *s) { return s->n; }
void sbuf_delete(struct sbuf *s) { free(s->b); free(s); }

int fls(int x) { return x ? 32 - __builtin_clz(x) : 0; }

uint32_t
calculate_crc32c(uint32_t c, const unsigned char *b, unsigned int l)
{
	while (l--) {
		c ^= *b++;
		for (int k = 0; k < 8; k++)
			c = c & 1 ? (c >> 1) ^ 0x82F63B78 : c >> 1;
	}
	return c;
}

int setup_getid(const char *d) { (void)d; return 0; }
int setgroupent(int x) { (void)x; return 1; }
int setpassent(int x) { (void)x; return 1; }
int strtofflags(char **a, unsigned long *b, unsigned long *c)
{ (void)a; (void)b; (void)c; return 0; }
NODE *spec(FILE *f) { (void)f; errx(1, "not built in"); }
void free_nodes(NODE *n) { (void)n; errx(1, "not built in"); }
unsigned nodetoino(unsigned t) { (void)t; errx(1, "not built in"); }

#define LEFT_OUT(name)							\
	void name##_prep_opts(fsinfo_t *o) { (void)o; }		\
	int name##_parse_opts(const char *s, fsinfo_t *o)		\
	{ (void)s; (void)o; return 0; }					\
	void name##_cleanup_opts(fsinfo_t *o) { (void)o; }		\
	void name##_makefs(const char *i, const char *d, fsnode *r,	\
	    fsinfo_t *o)						\
	{ (void)i; (void)d; (void)r; (void)o;				\
	  errx(1, "this makefs writes UFS images only"); }

LEFT_OUT(cd9660)
LEFT_OUT(msdos)
LEFT_OUT(zfs)
