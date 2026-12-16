#ifndef COURSE_WIRE_H
#define COURSE_WIRE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { KIND_AT = 6, UNITS_AT = 7 };
bool read_units(const unsigned char *src, size_t size, uint16_t *out);
extern unsigned calls;
unsigned sequence(void);

#endif
