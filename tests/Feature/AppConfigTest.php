<?php

it('memakai bahasa Indonesia dan data palsu id_ID', function () {
    expect(config('app.locale'))->toBe('id')
        ->and(config('app.faker_locale'))->toBe('id_ID');
});

it('memakai zona waktu UTC di aplikasi', function () {
    expect(config('app.timezone'))->toBe('UTC')
        ->and(date_default_timezone_get())->toBe('UTC');
});
