import fs from 'fs';
import path from 'path';
import { applySelection, clock, demandOf, validateProblem } from './problem';

const small = JSON.parse(fs.readFileSync(path.join(__dirname, '../../inputs/CVRPTW_SMALL.json'), 'utf8'));

test('accepts the bundled example and rejects broken files', () => {
  expect(validateProblem(small)).toBeNull();
  expect(validateProblem({})).toMatch(/depot/);
  expect(validateProblem({ ...small, customers: [{ id: 1 }] })).toMatch(/Customer 1/);
});

test('filters excluded rows and reads per-date demand', () => {
  expect(applySelection(small, { vehicles: [0], customers: [1, 2] }).customers).toHaveLength(2);
  expect(demandOf({ demands_units: { d: 4 } }, 'd')).toBe(4);
  expect(clock(605)).toBe('10:05');
});
