declare module "dotenv" {
  function config(): { parsed?: Record<string, string> };
  export default { config };
}
