// Copyright 2026 QMK
// SPDX-License-Identifier: GPL-2.0-or-later

#include "gtest/gtest.h"
#include "matrix.h"
#include "via_matrix_state.h"

extern "C" {
#include "test_matrix.h"
}

TEST(ViaMatrixState, HeldKeyIsNotReturnedInMatrixPayload) {
    clear_all_keys();
    press_key(2, 1);
    ASSERT_NE(matrix_get_row(1), 0);

    uint8_t matrix_payload[8] = {};
    via_get_switch_matrix_state(0, matrix_payload);

    for (uint8_t index = 0; index < sizeof(matrix_payload); ++index) {
        EXPECT_EQ(matrix_payload[index], 0) << "matrix response byte " << +index;
    }
}
