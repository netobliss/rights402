@php
    $preview = !empty($asset['preview_url'])
        ? app(\App\Services\Rights402Client::class)->previewUrl($asset)
        : null;
@endphp

<div class="col">
    <div class="r402-card h-100 overflow-hidden d-flex flex-column justify-content-between">
        @if($preview)
            <img
                src="{{ $preview }}"
                alt="{{ $asset['title'] }}"
                class="w-100 object-fit-cover border-bottom"
                style="height: 170px;"
            >
        @endif

        <div class="p-4 d-flex flex-column justify-content-between flex-grow-1">
            <div>
                <!-- Top Row: Category + Licence Badges -->
                <div class="d-flex justify-content-between align-items-start gap-2 mb-3">
                    <span class="badge rounded-pill bg-light text-secondary border px-2 py-1 text-uppercase fw-semibold" style="font-size: 0.68rem; letter-spacing: 0.04em;">
                        {{ $asset['category'] }}
                    </span>

                    <div class="d-flex flex-wrap justify-content-end gap-1">
                        @if(!empty($asset['commercial_use_allowed']))
                            <span class="badge rounded-pill bg-primary-subtle text-primary border border-primary-subtle px-2 py-1 fw-medium">
                                Commercial
                            </span>
                        @else
                            <span class="badge rounded-pill bg-warning-subtle text-warning-emphasis border border-warning-subtle px-2 py-1 fw-medium">
                                Non-Commercial
                            </span>
                        @endif

                        @if(!empty($asset['derivative_use_allowed']))
                            <span class="badge rounded-pill bg-info-subtle text-info-emphasis border border-info-subtle px-2 py-1 fw-medium">
                                Sampling allowed
                            </span>
                        @endif
                    </div>
                </div>

                <!-- Title & Creator -->
                <h5 class="fw-semibold text-dark mb-1">{{ $asset['title'] }}</h5>
                <div class="small text-secondary mb-3">
                    by <span class="fw-medium text-dark">{{ $asset['creator_name'] }}</span>
                </div>
            </div>

            <!-- Bottom Section: Price & Attribution -->
            <div>
                <div class="d-flex align-items-baseline justify-content-between mb-3">
                    <div class="d-flex align-items-baseline gap-1">
                        <span class="r402-figure fs-2 text-dark">{{ $asset['price_xlm'] }}</span>
                        <span class="fw-semibold text-secondary small">XLM</span>
                    </div>
                    <span class="small fw-medium text-secondary">
                        {{ $asset['licence_days'] ?? 30 }}-day licence
                    </span>
                </div>

                <div class="pt-3 border-top d-flex justify-content-between align-items-center small text-secondary">
                    <span>
                        {{ !empty($asset['attribution_required']) ? 'Attribution req.' : 'No attribution' }}
                    </span>
                    <span class="r402-hash py-1 px-2" style="font-size: 0.7rem;">
                        {{ $asset['id'] }}
                    </span>
                </div>
            </div>
        </div>
    </div>
</div>