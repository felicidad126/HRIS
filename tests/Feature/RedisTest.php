<?php

use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Str;

it('memakai klien predis', function () {
    expect(config('database.redis.client'))->toBe('predis');
});

it('bisa menulis dan membaca cache di Redis', function () {
    $kunci = 'uji:'.Str::uuid();

    Cache::store('redis')->put($kunci, 'ok', 30);

    expect(Cache::store('redis')->get($kunci))->toBe('ok');

    Cache::store('redis')->forget($kunci);
});
