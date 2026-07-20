/**
 * Jest test setup file.
 * This file runs before each test file and sets up the testing environment.
 */

// Add jest-dom matchers
import { expect } from 'vitest';
import * as matchers from '@testing-library/jest-dom';

expect.extend(matchers);