"""
Correlation model for generating correlated asset returns.

Uses the Cholesky decomposition of the covariance matrix to transform
independent standard normal draws into correlated draws.

If C = L * L^T (Cholesky), then for Z ~ N(0, I):
    X = L * Z  =>  X ~ N(0, C)
"""

import numpy as np
from typing import Optional


class CorrelationModel:
    """
    Encapsulates a covariance matrix and provides methods to generate
    correlated Gaussian random variates.

    Args:
        correlation_matrix:  n x n correlation matrix (must be positive semi-definite)
        volatilities:        1-D array of annualised volatilities, length n
    """

    def __init__(self, correlation_matrix: np.ndarray, volatilities: np.ndarray):
        self._n = len(volatilities)

        if correlation_matrix.shape != (self._n, self._n):
            raise ValueError(
                f"Correlation matrix shape {correlation_matrix.shape} "
                f"does not match number of assets {self._n}"
            )

        # Build covariance matrix: Σ_ij = σ_i * ρ_ij * σ_j
        vol_matrix = np.diag(volatilities)
        self._cov_matrix = vol_matrix @ correlation_matrix @ vol_matrix

        # Validate positive semi-definiteness; if not, regularise with nugget
        eigenvalues = np.linalg.eigvalsh(self._cov_matrix)
        if np.any(eigenvalues < -1e-10):
            raise ValueError("Covariance matrix is not positive semi-definite")

        # Cholesky decomposition (add small nugget for numerical stability)
        nugget = 1e-10 * np.eye(self._n)
        try:
            self._cholesky = np.linalg.cholesky(self._cov_matrix + nugget)
        except np.linalg.LinAlgError as e:
            raise ValueError(f"Cholesky decomposition failed: {e}")

    def generate_correlated_returns(self, num_sims: int) -> np.ndarray:
        """
        Generate correlated standard-normal variates.

        Returns:
            np.ndarray of shape (num_sims, n) where each row is a correlated
            set of returns for the n assets.
        """
        Z = np.random.standard_normal((self._n, num_sims))  # (n, num_sims)
        correlated = self._cholesky @ Z  # (n, num_sims)
        return correlated.T  # (num_sims, n)

    @property
    def covariance_matrix(self) -> np.ndarray:
        return self._cov_matrix.copy()

    @property
    def num_assets(self) -> int:
        return self._n

    @classmethod
    def identity(cls, n: int, volatilities: np.ndarray) -> "CorrelationModel":
        """Creates a CorrelationModel with zero correlation (identity matrix)."""
        return cls(np.eye(n), volatilities)

    @classmethod
    def constant_correlation(
        cls, n: int, rho: float, volatilities: np.ndarray
    ) -> "CorrelationModel":
        """Creates a CorrelationModel with constant pairwise correlation rho."""
        if not -1.0 <= rho <= 1.0:
            raise ValueError(f"Correlation rho must be in [-1, 1], got {rho}")
        corr = np.full((n, n), rho)
        np.fill_diagonal(corr, 1.0)
        return cls(corr, volatilities)
