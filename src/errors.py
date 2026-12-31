"""Errors the API turns into HTTP responses."""


class SolverError(Exception):
    status_code = 500


class InvalidProblem(SolverError):
    status_code = 422


class SolverUnavailable(SolverError):
    status_code = 400


class SolverBusy(SolverError):
    status_code = 503
