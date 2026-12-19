// Copyright 2026 QMK
// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

void     eeprom_test_reset_write_count(void);
uint32_t eeprom_test_get_write_count(void);

#ifdef __cplusplus
}
#endif
