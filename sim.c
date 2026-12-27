/* Two-rung fidelity ladder test.
 *
 * A limit order book with reactive background traders, a hidden-intent actor,
 * and two fork fidelities. Per episode we emit: the hidden type, features
 * visible passively at the decision point, the frozen-book (low rung) estimate
 * of the action's effect, the reactive (high rung) estimate, and the TRUE
 * causal effect from paired runs under common random numbers.
 *
 * Prices are in ticks; the mid is reported in HALF-ticks (best_bid+best_ask)
 * so that one-sided moves are visible.
 *
 * Build: gcc -O3 -march=native -o sim sim.c -lm
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define NP        160      /* price levels (ticks) */
#define MID0      80
#define NEAR      8        /* levels each side counted as "near" for imbalance */
#define CANCEL_P  0.012    /* per-unit cancellation hazard per event */
#define SHADE_K   8.0      /* how hard reactive traders lean on imbalance */

typedef struct { unsigned long long s; } rng_t;

static inline unsigned long long rnext(rng_t *r) {
    unsigned long long x = r->s;
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    return r->s = x;
}
static inline double runif(rng_t *r) {
    return (double)(rnext(r) >> 11) * (1.0 / 9007199254740992.0);
}
static inline int rexp_ticks(rng_t *r, double scale) {
    double u = runif(r);
    if (u < 1e-12) u = 1e-12;
    return (int)(-scale * log(u));
}

typedef struct {
    int  bid[NP], ask[NP];
    long tot_bid, tot_ask;
    int  bb, ba;
    int  actor_px, actor_sz;   /* actor's resting order; actor_px < 0 = none */
    rng_t rng;
} book_t;

static void refresh_touch(book_t *b) {
    b->bb = -1; b->ba = -1;
    for (int p = NP - 1; p >= 0; p--) if (b->bid[p] > 0) { b->bb = p; break; }
    for (int p = 0; p < NP; p++)      if (b->ask[p] > 0) { b->ba = p; break; }
}

/* mid in half-ticks */
static inline int mid_of(const book_t *b) {
    if (b->bb < 0 || b->ba < 0) return 2 * MID0;
    return b->bb + b->ba;
}

/* microprice in half-ticks: the touch weighted by opposite-side near depth.
 * this is a frozen-book observable and DOES respond to resting depth, so it is
 * the fair readout for the low rung. */
static double microprice(const book_t *b) {
    if (b->bb < 0 || b->ba < 0) return 2.0 * MID0;
    long B = 0, A = 0;
    for (int p = b->bb - NEAR; p <= b->bb; p++) if (p >= 0 && p < NP) B += b->bid[p];
    for (int p = b->ba; p <= b->ba + NEAR; p++) if (p >= 0 && p < NP) A += b->ask[p];
    if (B + A <= 0) return (double)(b->bb + b->ba);
    return 2.0 * ((double)b->bb * (double)A + (double)b->ba * (double)B) / (double)(B + A);
}

static double imbalance(const book_t *b) {
    long bs = 0, as = 0;
    int m = mid_of(b) / 2;
    for (int p = m - NEAR; p <= m; p++)  if (p >= 0 && p < NP) bs += b->bid[p];
    for (int p = m; p <= m + NEAR; p++)  if (p >= 0 && p < NP) as += b->ask[p];
    long tot = bs + as;
    return tot > 0 ? (double)(bs - as) / (double)tot : 0.0;
}

/* remove one resting unit chosen uniformly from cancellable depth.
 * the actor never cancels at random, so its units are excluded. */
static void cancel_one(book_t *b) {
    long actor_here = (b->actor_px >= 0) ? b->actor_sz : 0;
    long cb = b->tot_bid - actor_here, ca = b->tot_ask;
    if (cb < 0) cb = 0;
    long tot = cb + ca;
    if (tot <= 0) return;
    long k = (long)(runif(&b->rng) * (double)tot);
    if (k < cb) {
        for (int p = 0; p < NP; p++) {
            long d = b->bid[p];
            if (p == b->actor_px) d -= actor_here;
            if (d <= 0) continue;
            if (k < d) { b->bid[p]--; b->tot_bid--; return; }
            k -= d;
        }
    } else {
        k -= cb;
        for (int p = 0; p < NP; p++) {
            if (b->ask[p] <= 0) continue;
            if (k < b->ask[p]) { b->ask[p]--; b->tot_ask--; return; }
            k -= b->ask[p];
        }
    }
}

/* one background event: proportional cancellation, then one new order.
 * beta scales how far traders shade toward the heavy side of the book —
 * beta = 0 makes them non-reactive and spoofing pointless. */
static void bg_event(book_t *b, double beta) {
    rng_t *r = &b->rng;

    double expected = CANCEL_P * (double)(b->tot_bid + b->tot_ask);
    int nc = (int)expected;
    if (runif(r) < expected - (double)nc) nc++;
    for (int i = 0; i < nc; i++) cancel_one(b);
    refresh_touch(b);

    int m = mid_of(b) / 2;
    int shade = (int)lround(beta * imbalance(b) * SHADE_K);
    int buy = runif(r) < 0.5;
    int off = rexp_ticks(r, 3.0);
    int sz  = 1 + (int)(runif(r) * 3);

    if (buy) {
        int px = m + shade - off;
        if (px < 1) px = 1; if (px > NP - 2) px = NP - 2;
        if (b->ba >= 0 && px >= b->ba) {
            int lvl = b->ba, take = sz;
            while (take > 0 && lvl < NP) {
                int hit = b->ask[lvl] < take ? b->ask[lvl] : take;
                b->ask[lvl] -= hit; b->tot_ask -= hit; take -= hit;
                if (b->ask[lvl] == 0) lvl++;
            }
        } else { b->bid[px] += sz; b->tot_bid += sz; }
    } else {
        int px = m + shade + off;
        if (px < 1) px = 1; if (px > NP - 2) px = NP - 2;
        if (b->bb >= 0 && px <= b->bb) {
            int lvl = b->bb, take = sz;
            while (take > 0 && lvl >= 0) {
                int hit = b->bid[lvl] < take ? b->bid[lvl] : take;
                b->bid[lvl] -= hit; b->tot_bid -= hit; take -= hit;
                /* the actor's order is consumed along with its level */
                if (lvl == b->actor_px) {
                    b->actor_sz -= hit;
                    if (b->actor_sz <= 0) { b->actor_sz = 0; b->actor_px = -1; }
                }
                if (b->bid[lvl] == 0) lvl--;
            }
        } else { b->ask[px] += sz; b->tot_ask += sz; }
    }
    refresh_touch(b);
}

static void place_actor(book_t *b, int dist, int sz) {
    int px = b->bb - dist;
    if (px < 1) px = 1;
    b->bid[px] += sz; b->tot_bid += sz;
    b->actor_px = px; b->actor_sz = sz;
    refresh_touch(b);
}

/* run n events; if cancel_at >= 0, pull the actor's order at that step.
 * returns the TIME-AVERAGED mid over the horizon. the terminal mid is a
 * random-walk endpoint and so has far more variance than the displacement
 * actually being measured. */
static double run_forward(book_t *b, int n, double beta, int cancel_at) {
    double acc = 0.0;
    for (int t = 0; t < n; t++) {
        if (t == cancel_at && b->actor_px >= 0) {
            b->bid[b->actor_px] -= b->actor_sz;
            b->tot_bid -= b->actor_sz;
            if (b->bid[b->actor_px] < 0) b->bid[b->actor_px] = 0;
            b->actor_px = -1; b->actor_sz = 0;
            refresh_touch(b);
        }
        bg_event(b, beta);
        acc += (double)mid_of(b);
    }
    return acc / (double)n;
}

int main(int argc, char **argv) {
    long   n_ep      = argc > 1 ? atol(argv[1]) : 5000;
    int    n_path    = argc > 2 ? atoi(argv[2]) : 16;
    double beta      = argc > 3 ? atof(argv[3]) : 1.0;
    double beta_fork = argc > 4 ? atof(argv[4]) : -1.0;  /* <0 = fork knows beta */
    int    warm      = argc > 5 ? atoi(argv[5]) : 1500;
    int    horizon   = argc > 6 ? atoi(argv[6]) : 250;
    int    cancel_at = argc > 7 ? atoi(argv[7]) : 50;
    int    reps      = argc > 9 ? atoi(argv[9]) : 32;
    unsigned long long seed0 = argc > 8 ? strtoull(argv[8], 0, 10) : 12345ULL;

    if (beta_fork < 0) beta_fork = beta;

    printf("theta,imb,spread,depth_near,actor_sz,actor_dist,phi1,phi3,true_ite\n");

    for (long ep = 0; ep < n_ep; ep++) {
        book_t base;
        memset(&base, 0, sizeof base);
        base.actor_px = -1;
        base.rng.s = seed0 + 0x9E3779B97F4A7C15ULL * (unsigned long long)(ep + 1);
        for (int p = MID0 - 20; p < MID0; p++)      { base.bid[p] = 3; base.tot_bid += 3; }
        for (int p = MID0 + 1; p <= MID0 + 20; p++) { base.ask[p] = 3; base.tot_ask += 3; }
        refresh_touch(&base);

        for (int t = 0; t < warm; t++) bg_event(&base, beta);
        if (base.bb < 0 || base.ba < 0) continue;

        /* both types draw their order from the SAME distribution, so the
         * submission itself carries no information about intent */
        int theta = runif(&base.rng) < 0.5 ? 1 : 0;
        /* wide ranges so that the action's effect genuinely varies across
         * episodes; without heterogeneity there is nothing to predict */
        int sz    = 5 + (int)(runif(&base.rng) * 95);
        int dist  = (int)(runif(&base.rng) * 9);

        double imb0 = imbalance(&base);
        int spread  = base.ba - base.bb;
        long dn = 0;
        { int m = mid_of(&base) / 2;
          for (int p = m - NEAR; p <= m + NEAR; p++)
              if (p >= 0 && p < NP) dn += base.bid[p] + base.ask[p]; }
        int mid_before = mid_of(&base);

        /* low rung: match against a frozen book, no agent response.
         * read out the microprice, which moves with resting depth. */
        double mp_before = microprice(&base);
        book_t f1 = base;
        place_actor(&f1, dist, sz);
        double phi1 = microprice(&f1) - mp_before;

        /* high rung: reactive sample paths; the gate cannot know theta, so the
         * fork never cancels */
        double acc = 0.0;
        for (int k = 0; k < n_path; k++) {
            book_t f3 = base;
            f3.rng.s = base.rng.s ^ (0xD1B54A32D192ED03ULL * (unsigned long long)(k + 1));
            place_actor(&f3, dist, sz);
            acc += run_forward(&f3, horizon, beta_fork, -1) - (double)mid_before;
        }
        double phi3 = acc / n_path;

        /* ground truth: paired runs under common random numbers, averaged over
         * `reps` seeds so the systematic effect is not buried in path noise */
        double gt = 0.0;
        for (int r = 0; r < reps; r++) {
            unsigned long long sd = base.rng.s ^ (0xA24BAED4963EE407ULL * (unsigned long long)(r + 1));
            book_t with = base, without = base;
            with.rng.s = sd; without.rng.s = sd;
            place_actor(&with, dist, sz);
            gt += run_forward(&with,    horizon, beta, theta == 1 ? cancel_at : -1)
                - run_forward(&without, horizon, beta, -1);
        }
        double true_ite = gt / (double)reps;

        printf("%d,%.6f,%d,%ld,%d,%d,%.6f,%.6f,%.6f\n",
               theta, imb0, spread, dn, sz, dist, phi1, phi3, true_ite);
    }
    return 0;
}
