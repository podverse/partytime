declare module "dotenv" {
  function config(options?: { quiet?: boolean }): { parsed?: Record<string, string> };
  export default { config };
}
