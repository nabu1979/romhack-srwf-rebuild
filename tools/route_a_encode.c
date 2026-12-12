/* Route A track encoder (host tool): stereo s16le raw -> RAS1 blob.
 * Same exhaustive (filter, shift) search and tie-breaking as
 * tools/spu_adpcm.py encode_block, and the same loop-seam rule as
 * tools/route_a_stream.py (filter 0 at track start; loop segment
 * encoded three times, last pass stored).
 * Byte-identical output to the Python packer is asserted by
 * tools/test_route_a_encode.py.  Exists because the Python search
 * needs ~12 min per 90 s track; this needs well under a second.
 *
 * Usage: route_a_encode RATE INTRO_END_FRAME LOOP_END_FRAME IN.raw OUT.ras
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const int FILTERS[5][2] = {{0,0},{60,0},{115,-52},{98,-55},{122,-60}};

static int clamp16(int x){ return x < -32768 ? -32768 : x > 32767 ? 32767 : x; }

/* Encode one 28-frame block; returns squared error, updates history. */
static long long encode_block(const int16_t *pcm, int *old, int *older,
                              int filter0_only, uint8_t *out)
{
    long long best_err = -1;
    int best_f = 0, best_shift = 0, best_old = *old, best_older = *older;
    uint8_t best_q[28];
    int f, shift, i;
    for (f = 0; f < 5; f++) {
        if (filter0_only && f != 0) break;
        for (shift = 0; shift < 13; shift++) {
            int step = 1 << (12 - shift);
            int o = *old, oo = *older;
            long long err = 0;
            uint8_t qs[28];
            for (i = 0; i < 28; i++) {
                int pred = (o * FILTERS[f][0] + oo * FILTERS[f][1] + 32) >> 6;
                int diff = pcm[i] - pred + step / 2;
                int q = diff >= 0 ? diff / step : -((-diff + step - 1) / step);
                int sample;
                if (q < -8) q = -8;
                if (q > 7) q = 7;
                sample = clamp16(q * step + pred);
                err += (long long)(pcm[i] - sample) * (pcm[i] - sample);
                qs[i] = (uint8_t)(q & 15);
                oo = o; o = sample;
            }
            if (best_err < 0 || err < best_err) {
                best_err = err; best_f = f; best_shift = shift;
                best_old = o; best_older = oo;
                memcpy(best_q, qs, 28);
            }
        }
    }
    out[0] = (uint8_t)(best_f * 16 + best_shift);
    out[1] = 0;
    for (i = 0; i < 14; i++)
        out[2 + i] = (uint8_t)(best_q[2 * i] | (best_q[2 * i + 1] << 4));
    *old = best_old; *older = best_older;
    return best_err;
}

static void put32(uint8_t *p, uint32_t x)
{
    p[0] = x; p[1] = x >> 8; p[2] = x >> 16; p[3] = x >> 24;
}

int main(int argc, char **argv)
{
    long rate, intro_end, loop_end, frames, i;
    FILE *in, *out;
    int16_t *pcm;
    uint8_t header[64];
    long intro_blocks, loop_blocks, total_blocks, ch;
    long long sse[2] = {0, 0};

    if (argc != 6) {
        fprintf(stderr, "usage: %s RATE INTRO_END LOOP_END IN.raw OUT.ras\n",
                argv[0]);
        return 2;
    }
    rate = atol(argv[1]); intro_end = atol(argv[2]); loop_end = atol(argv[3]);
    in = fopen(argv[4], "rb");
    if (!in) { perror(argv[4]); return 1; }
    fseek(in, 0, SEEK_END);
    frames = ftell(in) / 4;
    fseek(in, 0, SEEK_SET);
    if (rate <= 0 || intro_end < 0 || loop_end <= intro_end ||
        loop_end > frames) {
        fprintf(stderr, "bad geometry: frames=%ld intro=%ld loop=%ld\n",
                frames, intro_end, loop_end);
        return 1;
    }
    pcm = malloc((size_t)frames * 4);
    if (!pcm || fread(pcm, 4, (size_t)frames, in) != (size_t)frames) {
        fprintf(stderr, "read failed\n");
        return 1;
    }
    fclose(in);

    intro_blocks = (intro_end + 27) / 28;
    loop_blocks = (loop_end - intro_end + 27) / 28;
    total_blocks = intro_blocks + loop_blocks;

    out = fopen(argv[5], "wb");
    if (!out) { perror(argv[5]); return 1; }
    memset(header, 0, sizeof header);
    memcpy(header, "RAS1", 4);
    put32(header + 4, (uint32_t)rate);
    put32(header + 8, (uint32_t)((4096 * rate + 22050) / 44100));
    put32(header + 12, (uint32_t)intro_blocks);
    put32(header + 16, (uint32_t)loop_blocks);
    put32(header + 20, (uint32_t)total_blocks);
    put32(header + 24, (uint32_t)intro_end);
    put32(header + 28, (uint32_t)loop_end);
    put32(header + 32, (uint32_t)(total_blocks * 16));
    fwrite(header, 1, 64, out);

    for (ch = 0; ch < 2; ch++) {
        int old = 0, older = 0;
        long b;
        int pass;
        for (b = 0; b < intro_blocks; b++) {
            int16_t block_pcm[28];
            uint8_t block[16];
            int j;
            for (j = 0; j < 28; j++) {
                long t = b * 28 + j;
                long src = t < intro_end ? t
                    : intro_end + (t - intro_end) % (loop_end - intro_end);
                block_pcm[j] = pcm[src * 2 + ch];
            }
            sse[ch] += encode_block(block_pcm, &old, &older, b == 0, block);
            fwrite(block, 1, 16, out);
        }
        /* Warm-up: three loop passes, only the last is stored. */
        for (pass = 0; pass < 3; pass++) {
            long long pass_sse = 0;
            for (b = 0; b < loop_blocks; b++) {
                int16_t block_pcm[28];
                uint8_t block[16];
                int j;
                for (j = 0; j < 28; j++) {
                    long src = intro_end +
                        (b * 28 + j) % (loop_end - intro_end);
                    block_pcm[j] = pcm[src * 2 + ch];
                }
                pass_sse += encode_block(block_pcm, &old, &older, 0, block);
                if (pass == 2) fwrite(block, 1, 16, out);
            }
            if (pass == 2) sse[ch] += pass_sse;
        }
    }
    fclose(out);
    printf("{\"rate\":%ld,\"intro_blocks\":%ld,\"loop_blocks\":%ld,"
           "\"blob_bytes\":%ld,\"sse_left\":%lld,\"sse_right\":%lld}\n",
           rate, intro_blocks, loop_blocks, 64 + total_blocks * 32,
           sse[0], sse[1]);
    (void)i;
    free(pcm);
    return 0;
}
