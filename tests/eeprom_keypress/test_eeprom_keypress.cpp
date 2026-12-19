// Copyright 2026 QMK
// SPDX-License-Identifier: GPL-2.0-or-later

#include "gtest/gtest.h"
#include "test_common.hpp"
#include "eeprom_test.h"

extern "C" {
#include "eeprom.h"
}

using testing::InSequence;

class EepromKeypress : public TestFixture {};

TEST_F(EepromKeypress, WriteCounterTracksEepromWrites) {
    eeprom_test_reset_write_count();
    eeprom_write_byte(reinterpret_cast<uint8_t *>(0), 0x55);

    EXPECT_EQ(eeprom_test_get_write_count(), 1);
}

TEST_F(EepromKeypress, OrdinaryKeySequenceDoesNotWriteEeprom) {
    TestDriver driver;
    auto       key_a = KeymapKey(0, 0, 0, KC_A);
    auto       key_b = KeymapKey(0, 0, 1, KC_B);

    set_keymap({key_a, key_b});

    {
        InSequence sequence;
        EXPECT_REPORT(driver, (KC_A));
        EXPECT_EMPTY_REPORT(driver);
        EXPECT_REPORT(driver, (KC_B));
        EXPECT_EMPTY_REPORT(driver);
    }

    eeprom_test_reset_write_count();
    tap_keys(key_a, key_b);

    EXPECT_EQ(eeprom_test_get_write_count(), 0);
    VERIFY_AND_CLEAR(driver);
}
