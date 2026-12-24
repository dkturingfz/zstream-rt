// Times zlib, or zlib-rs through zlib's interface. README.md says what a driver does.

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

// The length of what `file` decodes to, over all its members
static unsigned long decode(unsigned char *file, size_t size, unsigned char *out) {
    z_stream s;
    memset(&s, 0, sizeof s);
    check(inflateInit2(&s, file[0] == 31 ? 31 : 15) == Z_OK, "init");
    unsigned long total = 0;
    int status = Z_STREAM_END;
    for (size_t at = 0; at < size; at += ROOM) {
        s.next_in = file + at;
        s.avail_in = size - at < ROOM ? size - at : ROOM;
        do {
            if (status == Z_STREAM_END)
                check(inflateReset(&s) == Z_OK, "reset");
            s.next_out = out;
            s.avail_out = ROOM;
            status = inflate(&s, Z_NO_FLUSH);
            check(status == Z_OK || status == Z_STREAM_END || status == Z_BUF_ERROR, "invalid");
            total += ROOM - s.avail_out;
        } while (s.avail_in > 0 || (s.avail_out == 0 && status != Z_STREAM_END));
    }
    check(status == Z_STREAM_END, "short");
    inflateEnd(&s);
    return total;
}

int main(int count, char **arguments) {
    int runs = atoi(arguments[1]);
    unsigned char *out = malloc(ROOM);
    fprintf(stderr, "%s\n", zlibVersion());
    for (int i = 2; i < count; i++) {
        FILE *f = fopen(arguments[i], "rb");
        check(f != NULL, "open");
        fseek(f, 0, SEEK_END);
        size_t size = ftell(f);
        rewind(f);
        unsigned char *file = malloc(size);
        check(fread(file, 1, size, f) == size, "read");
        fclose(f);
        for (int run = 0; run < runs; run++) {
            struct timespec a, b;
            clock_gettime(CLOCK_MONOTONIC, &a);
            unsigned long total = decode(file, size, out);
            clock_gettime(CLOCK_MONOTONIC, &b);
            printf("%s %ld %lu\n", arguments[i], (b.tv_sec - a.tv_sec) * 1000000000L + b.tv_nsec - a.tv_nsec, total);
        }
        free(file);
    }
}
