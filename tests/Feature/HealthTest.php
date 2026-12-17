<?php

it('menjawab 200 di rute kesehatan /up', function () {
    $this->get('/up')->assertOk();
});

it('menjawab 200 di halaman awal', function () {
    $this->get('/')->assertOk();
});
