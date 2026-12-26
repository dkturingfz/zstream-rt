// Times the encoder of zlib, or of zlib-rs through zlib's interface. README.md says what a driver of encoders does.

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <zlib.h>

#define ROOM (1 << 16)

static void check(int ok, const char *what) {
    if (!ok) {
        fprintf(stderr, "%s\n", what);
        exit(1);
    }
}

// The length of the raw deflate stream for `file`
static unsigned long encode(int level, unsigned char *file, size_t size, unsigned char *out) {
    z_stream s;
    memset(&s, 0, sizeof s);
    check(deflateInit2(&s, level, Z_DEFLATED, -15, 8, Z_DEFAULT_STRATEGY) == Z_OK, "init");
    unsigned long total = 0;
    size_t at = 0;
    int status;
    do {
        size_t part = size - at < ROOM ? size - at : ROOM;
        s.next_in = file + at;
        s.avail_in = part;
        at += part;
        do {
            s.next_out = out;
            s.avail_out = ROOM;
            status = deflate(&s, at == size ? Z_FINISH : Z_NO_FLUSH);
            check(status != Z_STREAM_ERROR, "deflate");
            total += ROOM - s.avail_out;
        } while (s.avail_out == 0);
    } while (at < size);
    check(status == Z_STREAM_END, "short");
    deflateEnd(&s);
    return total;
}

int main(int count, char **arguments) {
    int level = atoi(arguments[1]), runs = atoi(arguments[2]);
    unsigned char *out = malloc(ROOM);
    fprintf(stderr, "%s\n", zlibVersion());
    for (int i = 3; i < count; i++) {
        FILE *f = fopen(arguments[i], "rb");
        check(f != NULL, "open");
        fseek(f, 0, SEEK_END);
        size_t size = ftell(f);
        rewind(f);
        unsigned char *file = malloc(size + 1);
        check(fread(file, 1, size, f) == size, "read");
        fclose(f);
        for (int run = 0; run < runs; run++) {
            struct timespec a, b;
            clock_gettime(CLOCK_MONOTONIC, &a);
            unsigned long total = encode(level, file, size, out);
            clock_gettime(CLOCK_MONOTONIC, &b);
            printf("%s %ld %lu\n", arguments[i], (b.tv_sec - a.tv_sec) * 1000000000L + b.tv_nsec - a.tv_nsec, total);
        }
        free(file);
    }
}
