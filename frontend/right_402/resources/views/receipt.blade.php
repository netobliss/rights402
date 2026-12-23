@extends('layouts.app')

@section('title', 'Licence Receipt — Rights402')

@section('content')
    <div class="mb-4">
        <a href="{{ route('catalog') }}" class="text-decoration-none small fw-medium text-secondary">
            ← Back to catalog
        </a>
        <h1 class="display-6 fw-bold text-dark mt-2 mb-0" style="letter-spacing: -0.02em;">
            Licence Receipt
        </h1>
    </div>

    <div class="glass-surface rounded-4 p-4 p-md-5">
        <div class="d-flex justify-content-between align-items-start flex-wrap gap-3 pb-4 border-bottom mb-4">
            <div>
                <div class="text-secondary small fw-medium mb-1">Receipt ID</div>
                <span class="r402-hash">{{ $receipt['id'] }}</span>
            </div>
            <div class="text-md-end">
                <div class="text-secondary small fw-medium mb-1">Amount Paid</div>
                <div class="r402-figure display-6 text-primary">
                    {{ $receipt['price_xlm'] }} <span class="fs-5 text-secondary">XLM</span>
                </div>
            </div>
        </div>

        <div class="row g-4 mb-4">
            <div class="col-md-6">
                <div class="text-secondary small fw-medium mb-1">Asset ID</div>
                <div class="fw-semibold text-dark">{{ $receipt['asset_id'] }}</div>
            </div>
            <div class="col-md-6">
                <div class="text-secondary small fw-medium mb-1">Creator</div>
                <div class="fw-semibold text-dark">{{ $receipt['creator_name'] }}</div>
            </div>
            <div class="col-md-6">
                <div class="text-secondary small fw-medium mb-1">Permitted Use</div>
                <span class="badge rounded-pill bg-primary-subtle text-primary border border-primary-subtle px-3 py-1">
                    {{ $receipt['permitted_use'] }}
                </span>
            </div>
            <div class="col-md-6">
                <div class="text-secondary small fw-medium mb-1">Expires At</div>
                <div class="fw-medium text-dark">{{ $receipt['expires_at'] }}</div>
            </div>
            <div class="col-12">
                <div class="text-secondary small fw-medium mb-1">Attribution Text</div>
                <div class="p-3 bg-white rounded-3 border small text-dark">
                    {{ $receipt['attribution_text'] }}
                </div>
            </div>
            <div class="col-12">
                <div class="text-secondary small fw-medium mb-1">File Hash</div>
                <div class="r402-hash d-block text-break">{{ $receipt['file_hash'] }}</div>
            </div>
            <div class="col-12">
                <div class="text-secondary small fw-medium mb-1">Stellar Testnet Transaction</div>
                <div class="d-flex flex-wrap align-items-center gap-2">
                    <span class="r402-hash text-break">{{ $receipt['stellar_tx_hash'] }}</span>
                    <a
                        href="https://stellar.expert/explorer/testnet/tx/{{ $receipt['stellar_tx_hash'] }}"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="btn btn-primary btn-sm"
                    >
                        View on Stellar Expert ↗
                    </a>
                </div>
            </div>
        </div>
    </div>
@endsection