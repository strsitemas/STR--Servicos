import { defineConfig } from '@playwright/test';
import base from './playwright.config';
export default defineConfig({ ...base, testMatch: '**/wc22-email.spec.ts', use: { ...base.use, launchOptions: process.env.STR_WC22_CHROMIUM ? { executablePath: process.env.STR_WC22_CHROMIUM } : {} } });
