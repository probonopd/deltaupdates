/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Simon Peter
 *
 * Forced into every file: what FreeBSD's makefs expects of its own headers and
 * C library, mapped to glibc and libbsd.
 */
#ifndef MAKEFS_COMPAT_H
#define MAKEFS_COMPAT_H

#define _GNU_SOURCE
#include <sys/types.h>
#include <sys/param.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <byteswap.h>
#include <endian.h>
#include <err.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <bsd/stdlib.h>
#include <bsd/string.h>
#include <bsd/unistd.h>
#include <bsd/vis.h>

#undef __unused
#define __unused __attribute__((unused))
#undef __dead
#define __dead __attribute__((noreturn))
#define __dead2 __attribute__((noreturn))
#define __printflike(a, b)
#define __FBSDID(x)
#define __RCSID(x)
#define __packed __attribute__((packed))
#define __aligned(x) __attribute__((aligned(x)))
#define __offsetof offsetof
#define __va_list va_list
#ifndef CTASSERT
#define CTASSERT(x) _Static_assert(x, "")
#endif
#define bswap16 bswap_16
#define bswap32 bswap_32
#define bswap64 bswap_64
#define roundup2(x, y) (((x) + ((y) - 1)) & (~((y) - 1)))
#define rounddown2(x, y) ((x) & (~((y) - 1)))
#undef MAXPHYS
#define MAXPHYS (1024 * 1024)
#define MAXBSIZE 65536
#ifndef ALLPERMS
#define ALLPERMS 07777
#endif
#ifndef dbtob
#define dbtob(x) ((off_t)(x) << 9)
#endif
typedef uint32_t fixpt_t;
typedef int64_t accmode_t;
#define st_atimensec st_atim.tv_nsec
#define st_mtimensec st_mtim.tv_nsec
#define st_ctimensec st_ctim.tv_nsec
#define strnunvis(d, n, s) strunvis(d, s)
#undef EINTEGRITY
#define EINTEGRITY 97

/* FreeBSD declares these in headers that Linux has without them. */
struct passwd;
int uid_from_user(const char *, uid_t *);
int gid_from_group(const char *, gid_t *);
int setpassent(int);
int setgroupent(int);
int strtofflags(char **, u_long *, u_long *);
void errc(int, int, const char *, ...);
long long strsuftoll(const char *, const char *, long long, long long);

#endif
