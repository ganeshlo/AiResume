import client from './client';

/** Real internet job listings — Remotive / Arbeitnow / The Muse / Adzuna / JSearch. */
export const externalJobsApi = {
  /**
   * GET /external-jobs/search/
   * Returns `{ count, sources, fetched_at, results: NormalizedJob[] }`.
   *
   * @param {object} params
   * @param {string} [params.q]
   * @param {string} [params.location]
   * @param {string} [params.country]            ISO-2 code (e.g. "in", "us")
   * @param {string} [params.employment_type]    FULL_TIME | PART_TIME | INTERNSHIP | APPRENTICESHIP | CONTRACT | TEMPORARY
   * @param {string} [params.experience_level]   ENTRY | JUNIOR | MID | SENIOR | LEAD | EXECUTIVE
   * @param {boolean}[params.remote_only]
   * @param {number} [params.max_days_old]       1..30, default 15
   * @param {number} [params.limit]              10..200, default 60
   */
  search: (params) => client.get('/external-jobs/search/', { params }),

  /** GET /external-jobs/postings/:id/ — a persisted posting (backs notification deep-links). */
  retrieve: (id)   => client.get(`/external-jobs/postings/${id}/`),

  /** Static enum lists + currently enabled providers. */
  meta:   ()       => client.get('/external-jobs/meta/'),
};
