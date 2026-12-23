@extends('layouts.app')

@section('title', 'Agent Result — Rights402')

@section('content')
    <div class="d-flex justify-content-between align-items-center flex-wrap gap-3 mb-4">
        <div>
            <a href="{{ route('catalog') }}" class="text-decoration-none small fw-medium text-secondary">
                ← Back to catalog
            </a>
            <h1 class="display-6 fw-bold text-dark mt-2 mb-0" style="letter-spacing: -0.02em;">
                Agent Decision
            </h1>
        </div>

        @if(($result['status'] ?? '') === 'licensed')
            <span class="badge rounded-pill bg-success-subtle text-success border border-success-subtle px-3 py-2 fs-6 fw-medium">
                ● Licensed
            </span>
        @else
            <span class="badge rounded-pill bg-warning-subtle text-warning-emphasis border border-warning-subtle px-3 py-2 fs-6 fw-medium">
                ● Refused
            </span>
        @endif
    </div>

    @if(($result['status'] ?? '') === 'licensed')
        <!-- Winning Hero Summary (Glass) -->
        <div class="glass-surface rounded-4 p-4 mb-4">
            <div class="row g-4 align-items-center">
                <div class="col-md-4">
                    <div class="text-secondary small fw-medium mb-1">Chosen Asset</div>
                    <div class="r402-figure fs-3 text-dark">{{ $result['chosen_asset_id'] }}</div>
                </div>
                <div class="col-md-3">
                    <div class="text-secondary small fw-medium mb-1">Amount Spent</div>
                    <div class="r402-figure fs-3 text-primary">
                        {{ $result['amount_spent_xlm'] }} <span class="fs-6 text-secondary">XLM</span>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="text-secondary small fw-medium mb-1">Remaining Budget</div>
                    <div class="r402-figure fs-3 text-dark">
                        {{ $result['budget_remaining_xlm'] }} <span class="fs-6 text-secondary">XLM</span>
                    </div>
                </div>
                <div class="col-md-2 text-md-end">
                    @if(!empty($result['receipt']['id']))
                        <a href="{{ route('receipt', ['receiptId' => $result['receipt']['id']]) }}" class="btn btn-primary">
                            View Receipt
                        </a>
                    @endif
                </div>
            </div>
        </div>

        <!-- Draft Text -->
        @if(!empty($result['draft_text']))
            <div class="r402-card p-4 mb-4">
                <div class="text-secondary small fw-semibold text-uppercase mb-2" style="letter-spacing: 0.04em;">
                    Generated Draft Text
                </div>
                <p class="mb-0 text-dark" style="line-height: 1.65;">{{ $result['draft_text'] }}</p>
            </div>
        @endif
    @else
        <!-- Refused Banner (Still HTTP 200) -->
        <div class="glass-surface rounded-4 p-4 mb-4 border-warning-subtle">
            <h5 class="fw-bold text-dark mb-1">No asset met all rules</h5>
            <p class="text-secondary mb-0">
                {{ $result['reason'] ?? 'No asset fits the budget and licence rules.' }}
            </p>
        </div>
    @endif

    <!-- Decisions List -->
    <div class="r402-card p-4">
        <h5 class="fw-semibold text-dark mb-3">Policy Evaluation Log</h5>
        <div class="list-group list-group-flush">
            @foreach($result['decisions'] ?? [] as $decision)
                <div class="list-group-item bg-transparent px-0 py-3 d-flex justify-content-between align-items-start gap-3">
                    <div>
                        <span class="r402-hash me-2">{{ $decision['asset_id'] }}</span>
                        <span class="text-dark small">{{ $decision['reason'] }}</span>
                    </div>
                    @if(($decision['action'] ?? '') === 'chosen')
                        <span class="badge rounded-pill bg-success-subtle text-success border border-success-subtle px-3 py-1">
                            Chosen
                        </span>
                    @else
                        <span class="badge rounded-pill bg-light text-secondary border px-3 py-1">
                            Rejected
                        </span>
                    @endif
                </div>
            @endforeach
        </div>
    </div>
@endsection