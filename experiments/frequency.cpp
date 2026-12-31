// Exact EF1/EF2 checks for the seeded frequency experiment.
// Compile with C++20 and keep assertions enabled for the literal cross-check.
#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

constexpr int MaxN = 5;
constexpr int MaxM = 8;
using BundleMasks = std::array<unsigned, MaxN>;
using Instance = std::array<std::array<std::array<int, MaxM>, MaxN>, MaxN>;

struct Allocation {
    BundleMasks mask{};
    int balance = 0;
};

std::vector<Allocation> make_allocations(int n, int m, bool ring) {
    int count = 1;
    for (int x = 0; x < m - ring; ++x) {
        count *= n;
    }
    std::vector<Allocation> result(count);
    for (int code = 0; code < count; ++code) {
        auto& out = result[code];
        int holders = code;
        if (ring) {
            out.mask[0] = 1u << (m - 1);
        }
        for (int x = 0; x < m - ring; ++x) {
            out.mask[holders % n] |= 1u << x;
            holders /= n;
        }
        for (int i = 0; i < n; ++i) {
            int size = std::popcount(out.mask[i]);
            out.balance += size * size;
        }
    }
    std::stable_sort(result.begin(), result.end(),
                     [](const Allocation& a, const Allocation& b) {
                         return a.balance < b.balance;
                     });
    return result;
}

Instance make_instance(std::mt19937& rng, int n, int m, int family, int cap) {
    Instance values{};
    std::uniform_int_distribution<int> any(0, 10);
    std::uniform_int_distribution<int> random_slot(0, 20);
    std::uniform_int_distribution<int> credit(1, cap);
    if (family == 0) {
        for (int i = 0; i < n; ++i) {
            for (int j = 0; j < n; ++j) {
                for (int x = 0; x < m; ++x) {
                    values[i][j][x] = any(rng);
                }
            }
        }
    } else {
        for (int x = 0; x < m - 1; ++x) {
            int worth = credit(rng);
            for (int i = 0; i < n; ++i) {
                values[i][i][x] = worth;
            }
        }
        for (int i = 0; i < n; ++i) {
            for (int j = 0; j < n; ++j) {
                if (family == 1) {
                    values[i][j][m - 1] = random_slot(rng);
                } else {
                    values[i][j][m - 1] = j == i ? cap :
                        j == (i + n - 1) % n ? 0 : 2 * cap;
                }
            }
        }
    }
    return values;
}

Instance make_differences(const Instance& values, int n, int m) {
    Instance diff{};
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            for (int x = 0; x < m; ++x) {
                diff[i][j][x] = values[i][i][x] - values[i][j][x];
            }
        }
    }
    return diff;
}

bool passes(const Instance& diff, int n, const BundleMasks& mask, int deletions) {
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            if (i == j || std::popcount(mask[i] | mask[j]) <= deletions) {
                continue;
            }
            int gain = 0, first = 0, second = 0;
            for (unsigned items = mask[i] | mask[j]; items; items &= items - 1) {
                int x = std::countr_zero(items);
                int d = diff[i][j][x];
                if (mask[i] & (1u << x)) {
                    d = -d;
                }
                gain += d;
                second = std::max(second, std::min(first, d));
                first = std::max(first, d);
            }
            if (gain > first + (deletions == 2 ? second : 0)) {
                return false;
            }
        }
    }
    return true;
}

bool literal(const Instance& values, int n, int m, const BundleMasks& mask, int deletions) {
    std::array<int, MaxM> holder{};
    for (int i = 0; i < n; ++i) {
        for (int x = 0; x < m; ++x) {
            if (mask[i] & (1u << x)) {
                holder[x] = i;
            }
        }
    }
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            if (i == j) {
                continue;
            }
            bool okay = false;
            for (unsigned remove = 0; remove < (1u << m) && !okay; ++remove) {
                if (std::popcount(remove) > deletions) {
                    continue;
                }
                int original = 0, swapped = 0;
                for (int x = 0; x < m; ++x) {
                    if (remove & (1u << x)) {
                        continue;
                    }
                    int k = holder[x];
                    original += values[i][k][x];
                    swapped += values[i][k == i ? j : k == j ? i : k][x];
                }
                okay = original >= swapped;
            }
            if (!okay) {
                return false;
            }
        }
    }
    return true;
}

bool exists(const Instance& values, const Instance& diff, int n, int m,
            const std::vector<Allocation>& order, int deletions, bool ring) {
    std::array<int, 1 << (MaxM - 1)> sums{};
    unsigned credits = (1u << (m - 1)) - 1;
    if (ring && deletions == 1) {
        for (unsigned mask = 1; mask <= credits; ++mask) {
            sums[mask] = sums[mask & (mask - 1)] + values[0][0][std::countr_zero(mask)];
        }
    }
    for (const auto& allocation : order) {
        const auto& mask = allocation.mask;
        if (ring && deletions == 1 && sums[mask[0] & credits] != sums[mask[1]]) {
            continue;
        }
        if (passes(diff, n, mask, deletions)) {
            return true;
        }
    }
    return false;
}

void cross_check() {
    std::mt19937 rng(314159);
    constexpr int n = 3, m = 5;
    const auto all = make_allocations(n, m, false);
    const auto fixed = make_allocations(n, m, true);
    for (int family = 0; family < 3; ++family) {
        for (int trial = 0; trial < 60; ++trial) {
            auto values = make_instance(rng, n, m, family, 10);
            auto diff = make_differences(values, n, m);
            for (int k = 1; k <= 2; ++k) {
                bool any_literal = false;
                for (const auto& allocation : all) {
                    bool expected = literal(values, n, m, allocation.mask, k);
                    any_literal |= expected;
                    assert(passes(diff, n, allocation.mask, k) == expected);
                }
                assert(exists(values, diff, n, m, family == 2 ? fixed : all, k, family == 2)
                       == any_literal);
            }
        }
    }
}

int main(int argc, char** argv) {
    if (argc != 3) {
        throw std::runtime_error("usage: frequency csv-path trials-per-cell");
    }
    cross_check();
    std::ofstream out(argv[1]);
    if (!out) {
        throw std::runtime_error("failed to open output");
    }
    const int trials = std::stoi(argv[2]);
    constexpr int seed = 20270101;
    constexpr double z = 1.959963984540054;
    out << "family,agents,items,credit_cap,trials,no_ef1,no_ef2,wilson_lower,wilson_upper,seed,cell_seed\n";
    out << std::fixed << std::setprecision(9);
    for (int n = 3; n <= 5; ++n) {
        for (int m = 3; m <= 8; ++m) {
            const auto all = make_allocations(n, m, false);
            const auto fixed = make_allocations(n, m, true);
            for (int cell = 0; cell < 5; ++cell) {
                const int family = std::min(cell, 2);
                const int cap = cell == 3 ? 3 : cell == 4 ? 100 : 10;
                const auto& order = family == 2 ? fixed : all;
                const int cell_seed = seed + 1000 * n + 10 * m + cell;
                std::mt19937 rng(cell_seed);
                int no_ef1 = 0, no_ef2 = 0;
                for (int k = 0; k < trials; ++k) {
                    auto values = make_instance(rng, n, m, family, cap);
                    auto diff = make_differences(values, n, m);
                    bool is_ef1 = exists(values, diff, n, m, order, 1, family == 2);
                    if (family == 2 && m == 3) {
                        assert(is_ef1 == (values[0][0][0] == values[0][0][1]));
                    }
                    if (!is_ef1) {
                        ++no_ef1;
                        no_ef2 += !exists(values, diff, n, m, order, 2, family == 2);
                    }
                }
                const double p = double(no_ef1) / trials;
                const double denominator = 1 + z * z / trials;
                const double center = (p + z * z / (2 * trials)) / denominator;
                const double margin = z * std::sqrt(p * (1 - p) / trials
                    + z * z / (4.0 * trials * trials)) / denominator;
                const char* label = family == 0 ? "any" : family == 1 ? "random_slot" : "ring_slot";
                out << label << ',' << n << ',' << m << ',' << (family == 0 ? 0 : cap)
                    << ',' << trials << ',' << no_ef1 << ',' << no_ef2 << ','
                    << std::max(0.0, center - margin) << ',' << std::min(1.0, center + margin)
                    << ',' << seed << ',' << cell_seed << std::endl;
            }
        }
    }
}
