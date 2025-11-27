#!/usr/bin/perl

# モジュール宣言/変数初期化
use strict;
my %cf;

# clipmail 設定（告知 用）
$cf{version} = 'clipmail v6.0';

#===========================================================
#  ▼基本設定（告知 用）
#===========================================================

# このプログラムの文字コード
$cf{kcode} = 'utf8';

# 管理者用パスワード（ログDL等に使用・必要なら変更）
$cf{password} = '0123';

# 送信先メールアドレス（★告知の宛先）
$cf{mailto} = 'kuraw-h@pref.tottori.lg.jp,koshin@jp-roady.net';

# sendmail
$cf{sendmail}  = '/usr/sbin/sendmail';
$cf{send_fcmd} = 0;   # -f付与しない（SPF/DMARCで弾かれにくい）

# 文字コード自動判別（通常0でOK）
$cf{conv_code} = 0;

# メール本文のエンコード（0:ISO-2022-JP 7bit / 1:UTF-8 Base64）
$cf{send_b64}  = 0;

# 表示名の置換（確認画面・ログ表示用）
$cf{replace} = {
  'name'                  => 'お名前',
  'email'                 => 'メールアドレス',
  'コメント'              => 'コメント',
  '同窓会・クラス会タイトル'  => 'タイトル',
  '会費(税込)'              => '会費(税込)',
};

# 添付は告知では使わない想定
$cf{attach}    = 0;
$cf{extension} = "gif,jpg,jpeg,png,bmp,pdf";  # 未使用でも定義は残す
$cf{img_max_w} = 200;
$cf{img_max_h} = 150;

# 最大受信サイズ（Byte）
$cf{maxdata} = 1048576; # 1MB

# 自動返信（告知にも自動返信を返す場合は1）
$cf{auto_res}  = 1;

# ログ保存数（重複送信防止にも使う）
$cf{keep_log}  = 200;

# メール件名（管理側受信）
$cf{subject}   = '【同窓会開催の告知】尚操会HPメールフォームから';

# 複数フォーム用の件名（未使用ならそのまま）
$cf{multi_sub} = {
  1 => '資料請求フォーム',
  2 => 'ご注文フォーム',
  3 => 'ご感想連絡フォーム',
};

# 自動返信の件名
$cf{sub_reply} = '【尚操会事務局】同窓会・クラス会の開催告知を承りました';

# 本体/管理 CGI のURLパス（相対でOK）
$cf{mail_cgi}  = './clipmail.cgi';
$cf{admin_cgi} = './admin.cgi';

# ログ/セッション（★告知 用の独立ファイルに）
$cf{logfile} = './data/log.cgi';
$cf{sesfile} = './data/ses.cgi';

# 一時ディレクトリ（未使用でも作成しておくと安全）
$cf{uplurl}  = './upl';
$cf{upldir}  = './upl';

# テンプレート
$cf{tmpldir} = './tmpl';

# セッション有効時間（分）
$cf{sestime} = 30;

# 送信後の挙動（1=自動ジャンプ / 0=thanks.html表示）
$cf{reload} = 0;
$cf{back}   = 'https://shosokai.info/';   # ★HTTPSで

# name正当性チェック（全角nameを使うので0でもOK。1でも通ります）
$cf{check_key} = 0;

# POST限定
$cf{postonly} = 1;

# アクセス制限・禁止ワード（必要なら設定）
$cf{denyhost} = '';
$cf{no_wd}    = '';

# 逆引き（基本0）
$cf{gethostbyaddr} = 0;

#===========================================================
#  ▲設定完了
#===========================================================

# for content-type charset
$cf{charset} = $cf{kcode} eq 'utf8' ? 'utf-8' : 'shift_jis';

# 文字コード変換モジュールを unicode に変更
# require './lib/jcode.pl'; ## ← jcode.plの読み込みを停止
$cf{conv_pm} = 'unicode'; ## ← 'j' から 'unicode' に変更


# 設定値を返す
sub set_init {
  return %cf;
}

1;