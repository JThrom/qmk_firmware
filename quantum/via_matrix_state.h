// Copyright 2026 QMK
// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <stdint.h>

#include "matrix.h"

#if defined(SECURE_ENABLE)
#    include "secure.h"
#endif

static inline void via_get_switch_matrix_state(uint8_t offset, uint8_t *data) {
    uint8_t rows = 28 / ((MATRIX_COLS + 7) / 8);
    uint8_t i    = 0;
    for (uint8_t row = 0; row < rows && row + offset < MATRIX_ROWS; row++) {
#if defined(VIA_INSECURE)
        matrix_row_t value = matrix_get_row(row + offset);
#elif defined(SECURE_ENABLE)
        matrix_row_t value = 0;
        if (secure_is_unlocked()) {
            value = matrix_get_row(row + offset);
        }
#else
        matrix_row_t value = 0;
#endif
#if (MATRIX_COLS > 24)
        data[i++] = (value >> 24) & 0xFF;
#endif
#if (MATRIX_COLS > 16)
        data[i++] = (value >> 16) & 0xFF;
#endif
#if (MATRIX_COLS > 8)
        data[i++] = (value >> 8) & 0xFF;
#endif
        data[i++] = value & 0xFF;
    }
}
