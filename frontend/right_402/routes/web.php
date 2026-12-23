<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\RightsController;

Route::get('/', [RightsController::class, 'catalog'])->name('catalog');
Route::post('/agent/run', [RightsController::class, 'runAgent'])->name('agent.run');
Route::get('/result/{runId}', [RightsController::class, 'result'])->name('result');
Route::get('/receipt/{receiptId}', [RightsController::class, 'receipt'])->name('receipt');