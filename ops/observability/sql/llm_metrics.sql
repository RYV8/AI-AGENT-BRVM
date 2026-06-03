-- Tableau de bord minimal des appels LLM

-- 1) Volume par fournisseur / modele / profil
select
  provider_used,
  model_used,
  profile,
  count(*) as runs,
  round(avg(llm_latency_ms)::numeric, 2) as avg_latency_ms,
  sum(coalesce(llm_input_tokens, 0)) as total_prompt_tokens,
  sum(coalesce(llm_output_tokens, 0)) as total_completion_tokens,
  round(sum(coalesce(llm_estimated_cost_usd, 0))::numeric, 6) as total_estimated_cost_usd
from analysis_runs
where started_at >= now() - interval '7 days'
  and status in ('completed', 'failed')
group by provider_used, model_used, profile
order by total_estimated_cost_usd desc nulls last;

-- 2) Taux de fallback par profil
select
  profile,
  count(*) as runs,
  sum(case when coalesce(fallback_count, 0) > 0 then 1 else 0 end) as runs_with_fallback,
  round(
    (sum(case when coalesce(fallback_count, 0) > 0 then 1 else 0 end)::numeric / nullif(count(*), 0)) * 100,
    2
  ) as fallback_rate_pct
from analysis_runs
where started_at >= now() - interval '7 days'
group by profile
order by fallback_rate_pct desc nulls last;

-- 3) Depassement budget par profil
select
  profile,
  count(*) filter (where coalesce((metadata_json->>'budget_exceeded')::boolean, false)) as budget_exceeded_runs,
  count(*) as total_runs,
  round(
    (count(*) filter (where coalesce((metadata_json->>'budget_exceeded')::boolean, false))::numeric / nullif(count(*), 0)) * 100,
    2
  ) as budget_exceeded_rate_pct
from analysis_runs
where started_at >= now() - interval '7 days'
group by profile
order by budget_exceeded_rate_pct desc nulls last;
