mode ?= debug
opts_debug = -O0 -g
opts_release = -O2
objects = $(mode)/demo.o
app = $(mode)/demo

all: $(app)

$(app): $(objects)
	$(CC) $^ -o $@

$(mode)/%.o: %.c
	mkdir -p $(mode)
	$(CC) -std=c17 -Wall -Wextra -Werror $(opts_$(mode)) -c $< -o $@

.PHONY: all
