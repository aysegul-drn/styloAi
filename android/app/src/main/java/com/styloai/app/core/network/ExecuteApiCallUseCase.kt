package com.styloai.app.core.network

import javax.inject.Inject

class ExecuteApiCallUseCase @Inject constructor(
    private val errorMapper: RetrofitErrorMapper,
) {
    suspend operator fun <T> invoke(block: suspend () -> T): ApiResult<T> =
        try {
            ApiResult.Success(block())
        } catch (throwable: Throwable) {
            ApiResult.Failure(errorMapper.map(throwable))
        }
}
