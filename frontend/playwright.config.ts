import {defineConfig} from '@playwright/test';

export default defineConfig({
 testDir:'./e2e',
 use:{baseURL:'http://127.0.0.1:8000',browserName:'chromium'},
 webServer:{command:'python -m uvicorn api:app --host 127.0.0.1 --port 8000',cwd:'..',url:'http://127.0.0.1:8000/api/health',reuseExistingServer:false,timeout:30000},
 workers:1,
 reporter:'list'
});
