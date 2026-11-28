/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_MOCK?: string;
  readonly VITE_MOCK_ATENDE_EM?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
