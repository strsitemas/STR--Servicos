import { defineConfig } from '@playwright/test';
import base from './playwright.config';
export default defineConfig({ ...base, testMatch:'**/wc29-perfil.spec.ts', use:{...base.use,launchOptions:process.env.STR_WC29_CHROMIUM?{executablePath:process.env.STR_WC29_CHROMIUM}:{}} });
