// Validasi fixture kontrak 1.3 dengan schema Zod Dashboard (build dist/).
//   node tests/contract/validate_v13_with_zod.cjs <dashboard_backend_dir> <fixtures_dir>
// Output: JSON [{name, schema, expected, valid, supported, paths}] ke stdout.
// Pemetaan schema mengikuti backend/test/contract/intel-1.3-fixtures.spec.ts di repo Dashboard.
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');

const [backendDir, fixturesDir] = process.argv.slice(2).map((p) => path.resolve(p));
const dist = path.join(backendDir, 'dist', 'shared', 'schemas');
const load = (name) => require(path.join(dist, name));
const { z } = createRequire(path.join(backendDir, 'package.json'))('zod');
const v13 = load('intel-1.3.schema.js');
const tools = load('intel-1.3-tools.schema.js');
const imports = load('intel-1.3-import.schema.js');
const knowledge = load('intel-1.3-knowledge.schema.js');

const SCHEMAS = {
  job_spec: v13.jobSpec13Schema,
  job_estimate_input: v13.jobEstimate13InputSchema,
  job_create_input: v13.jobCreate13InputSchema,
  job_review_input: v13.jobReviewInputSchema,
  job_resume_input: v13.jobResumeInputSchema,
  estimate: v13.estimate13Schema,
  job_accepted: v13.jobAccepted13Schema,
  job_view: v13.jobView13Schema,
  job_review_output: v13.jobReviewOutputSchema,
  job_resume_output: v13.jobResumeOutputSchema,
  // Dashboard tidak mengekspor schema halaman berdiri sendiri; susun dari bagian yang diekspor
  page_input: z.object(v13.pageInputShape),
  page_meta: v13.pageOf(z.unknown()).omit({ items: true }),
  upload_accepted: tools.uploadAcceptedSchema,
  mi_kpis_input: tools.miKpisInputSchema,
  mi_kpis: tools.miKpisSchema,
  ci_company_list_input: tools.ciCompanyListInputSchema,
  ci_company_list: tools.ciCompanyListSchema,
  company_profile: tools.companyProfileSchema,
  ci_geo_clusters_input: tools.ciGeoClustersInputSchema,
  geo_clusters: tools.geoClustersSchema,
  opp_list_input: tools.oppListInputSchema,
  opp_list: tools.oppListSchema,
  opp_explain: tools.oppExplainSchema,
  ct_batch: tools.ctBatchSchema,
  kn_asset_list: tools.knAssetListSchema,
  data_export_input: tools.dataExportInputSchema,
  data_export: tools.dataExportSchema,
  upload_profile: imports.uploadProfileSchema,
  import_batch_list: imports.importBatchListSchema,
  import_batch_detail: imports.importBatchDetailSchema,
  import_row_list: imports.importRowListSchema,
  import_row_decide_input: imports.ciImportRowDecideInputSchema,
  import_row_decision: imports.importRowDecisionSchema,
  import_rollback: imports.importRollbackSchema,
  cf_target_list: imports.cfTargetListSchema,
  cf_target: imports.cfTargetSchema,
  cf_target_update_input: imports.cfTargetUpdateInputSchema,
  kn_search: knowledge.knSearchSchema,
  kn_card_list: knowledge.knCardListSchema,
  kn_card_decide_input: knowledge.knCardDecideInputSchema,
  kn_card_decision: knowledge.knCardDecisionSchema,
  knowledge_card: knowledge.knowledgeCardSchema,
  doctrine: knowledge.doctrineSchema,
  pb_list: knowledge.pbListSchema,
  playbook: knowledge.playbookSchema,
  pb_save_input: knowledge.pbSaveInputSchema,
  pb_run: knowledge.pbRunSchema,
  kg_graph: knowledge.kgGraphSchema,
  kg_neighbors: knowledge.kgNeighborsSchema,
};

const paths = (error, prefix = '') =>
  error.issues.flatMap((i) => {
    const keys = i.code === 'unrecognized_keys' ? i.keys : [undefined];
    return keys.map((k) => prefix + [...i.path.map(String), ...(k ? [k] : [])].join('.'));
  });

function errorsOf(fx) {
  if (fx.schema === 'event') {
    const env = v13.event13EnvelopeSchema.safeParse(fx.payload);
    if (!env.success) return paths(env.error);
    const data = v13.event13DataSchemas[env.data.event_type].safeParse(env.data.data);
    return data.success ? [] : paths(data.error, 'data.');
  }
  const r = SCHEMAS[fx.schema].safeParse(fx.payload);
  return r.success ? [] : paths(r.error);
}

const results = [];
for (const file of fs.readdirSync(fixturesDir).filter((f) => f.endsWith('.json')).sort()) {
  const fx = JSON.parse(fs.readFileSync(path.join(fixturesDir, file), 'utf8'));
  const supported = fx.schema === 'event' || fx.schema in SCHEMAS;
  const errors = supported ? errorsOf(fx) : [];
  results.push({ name: fx.name, schema: fx.schema, expected: fx.valid, valid: errors.length === 0, supported, paths: errors });
}
process.stdout.write(JSON.stringify(results));
