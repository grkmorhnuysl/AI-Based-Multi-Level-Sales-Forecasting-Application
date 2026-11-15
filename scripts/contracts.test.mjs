import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8');
const json = path => JSON.parse(read(path));
// F00 fixture checker only. Full CSV parsing/import belongs to F03.
function fixture(name) {
  const [header, ...rows] = read('data/fixtures/' + name).trim().split(/\r?\n/);
  const fields = header.split(',');
  return rows.map(line => {
    assert.ok(!line.includes('"'), 'F00 examples use no quoted fields');
    const values = line.split(',');
    assert.equal(values.length, fields.length);
    return Object.fromEntries(fields.map((key, index) => [key, values[index]]));
  });
}
function money(value) {
  assert.match(value, /^\d{1,16}(\.\d{1,4})?$/);
  const [whole, fraction = ''] = value.split('.');
  const scaled = BigInt(whole) * 10000n + BigInt(fraction.padEnd(4, '0'));
  assert.ok(scaled > 0n);
  return scaled;
}
function errors(rows) {
  const keys = new Set();
  return rows.flatMap((row, index) => {
    try {
      assert.match(row.sale_date, /^\d{4}-\d{2}-\d{2}$/);
      assert.equal(new Date(row.sale_date).toISOString().slice(0, 10), row.sale_date);
      for (const field of ['invoice_no', 'product_id', 'source_sheet']) assert.ok(row[field].trim());
      assert.ok(!/^[cC]/.test(row.invoice_no));
      for (const field of ['quantity', 'source_row']) assert.match(row[field], /^[1-9]\d*$/);
      assert.equal(money(row.revenue), BigInt(row.quantity) * money(row.unit_price));
      const key = JSON.stringify([row.source_sheet, row.source_row]);
      assert.ok(!keys.has(key));
      keys.add(key);
      return [];
    } catch { return [index + 2]; }
  });
}
test('valid synthetic fixture preserves nullable dimensions and distinct source rows', () => {
  const rows = fixture('valid_small.csv');
  assert.deepEqual(errors(rows), []);
  assert.equal(rows[0].product_id, '0001');
  assert.equal(rows[1].customer_id, '');
  assert.equal(rows[1].country, '');
  assert.equal(rows.reduce((sum, row) => sum + money(row.revenue), 0n), 162500n);
  assert.equal(rows[0].invoice_no, rows[2].invoice_no);
});
test('invalid date identifies only physical CSV line 3', () => {
  assert.deepEqual(errors(fixture('invalid_date.csv')), [3]);
});
test('canonical dates reject timestamps, suffixes and compact dates', () => {
  const [row] = fixture('valid_small.csv');
  for (const sale_date of ['2011-01-31oops', '2011-01-31 12:00:00', '2011-02-30', '20110131']) {
    assert.deepEqual(errors([{ ...row, sale_date }]), [2], sale_date);
  }
});
test('duplicate provenance and incorrect revenue are invalid', () => {
  const rows = fixture('valid_small.csv');
  assert.deepEqual(errors([rows[0], rows[0]]), [3]);
  assert.deepEqual(errors([{ ...rows[0], revenue: '7.0001' }]), [2]);
});
test('fixed periods do not overlap and match promised horizons', () => {
  const e = json('docs/contracts/experiment-v1.json');
  const serial = value => { const [y, m] = value.split('-').map(Number); return y * 12 + m; };
  for (const [fit, holdout] of [['development_fit', 'validation'], ['test_fit', 'test'], ['demo_fit', 'demo_forecast']]) {
    assert.equal(serial(e[fit].end) + 1, serial(e[holdout].start));
    assert.equal(serial(e[holdout].end) - serial(e[holdout].start) + 1, e[holdout].horizon);
  }
  assert.equal(e.eligibility.cohort_cutoff, e.development_fit.end);
  assert.deepEqual(e.pooled_xgboost.grid, [
    { max_depth: 2, n_estimators: 50 }, { max_depth: 2, n_estimators: 100 },
    { max_depth: 3, n_estimators: 50 }, { max_depth: 3, n_estimators: 100 },
  ]);
  assert.equal(e.selection.partition, 'validation');
  assert.equal(e.selection.minimum_relative_mae_improvement, 0.05);
});
test('enum and experiment primary target agree', () => {
  const enums = json('docs/contracts/enums.json');
  const experiment = json('docs/contracts/experiment-v1.json');
  assert.equal(enums.primary_target, experiment.target);
  assert.equal(enums.currency, experiment.currency);
  assert.deepEqual(enums.scope, ['company', 'country', 'product', 'customer']);
});
