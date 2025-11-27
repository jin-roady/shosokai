#!/usr/bin/perl

## SYNCKGRAPHICA Mailform (rewritten for UTF-8, no Jcode) / 2025-09-25

use strict;
use warnings;
use Encode qw(encode);
use MIME::Base64;

#------------------------------------------
#  一般設定（kokuchi と同等運用）
#------------------------------------------

# 00. テスト送信制御（0で本送信）
my %conf;
$conf{'debug'} = 0;

# 03. スパムブロック
$conf{'spam_block'}     = 1;  # [url]/[link]/</a> を含む送信をブロック
$conf{'spam_url_block'} = 1;  # URL含有でブロック
$conf{'spam_message'}   = 'スパム行為の可能性があるため、送信できません。<br />送信内容にURLを含める事はできません。';

# 04. sendmail のパス
$conf{'sendmail'} = '/usr/sbin/sendmail';

# 06. 設置者のアドレス（カンマ区切り）
$conf{'mailto'} = 'kuraw-h@pref.tottori.lg.jp,koshin@jp-roady.net';

# 07. 送信完了時にリダイレクトするURL
$conf{'thanks'} = 'https://shosokai.info';

# 08. 設置者に届くメール件名
$conf{'subject'} = '尚操会HPメールフォームから';

# 09. 送信者に届くメール件名・本文（自動返信）
$conf{'res_subject'} = '【尚操会事務局】同窓会・クラス会の開催報告を承りました';
$conf{'res_body'} = <<'__RES_BODY_EOF__';
この度は同窓会・クラス会の開催報告をお申込みいただきありがとうございます。
お申込み内容はホームページへ掲載させていただきます。
また改めて担当者よりご連絡をさせていただきます。

─ご送信内容の確認─────────────────
<resbody>
──────────────────────────

このメールに心当たりの無い場合は、お手数ですが
下記連絡先までお問い合わせください。

この度はお問い合わせ重ねてお礼申し上げます。
━━━━━━━━━━━━━━━━━━━━━━━━━━
　鳥取県立倉吉西高等学校同窓会 尚操会事務局
　〒682-0925 鳥取県倉吉市秋喜20番地
　TEL : 0858-28-1811 / FAX : 0858-28-1812
　http://shosokai.info
━━━━━━━━━━━━━━━━━━━━━━━━━━
__RES_BODY_EOF__

# 11. Yahooジオプラス互換（使わない）
$conf{'geoplus'} = 0;

#------------------------------------------
#  高度な設定
#------------------------------------------

# 01. リファラチェック
$conf{'domain_check'} = 1;
$conf{'domain'}       = $ENV{'SERVER_NAME'} || '';

# 02. HTML側での設定を無効化（タダ乗り対策）
$conf{'html_vals_disabled'} = 1;

# 03. 全英文のみの送信を拒否（日本語必須） 1:ON / 0:OFF
$conf{'language_check'}     = 1;

# 11. 通し番号ファイル
$conf{'serial_file'} = 'count.dat';

# 12. 件名に通し番号を付与
$conf{'subject_serial'} = 1;

# 12b. 送信履歴（必要なら有効化）
# $conf{'log_file'}   = 'sendlog.cgi';
# $conf{'log_passwd'} = '0123';

# 13. 送信文字コード（UTF-8固定・Base64）
$conf{'charset'} = 'UTF-8';

#------------------------------------------
#  内部変数
#------------------------------------------
my ($sec,$min,$hour,$day,$mon,$year) = (localtime time)[0..5];
$mon++; $year+=1900;

my $posted_body = sprintf("%04d-%02d-%02d %02d:%02d:%02d\n\n",$year,$mon,$day,$hour,$min,$sec);
$conf{'download_file_name'} = sprintf("%04d-%02d-%02d.csv",$year,$mon,$day); # 日次でOK

my (@field,@record,@csv);
push @field,  "DATE";
push @record, sprintf("%04d-%02d-%02d %02d:%02d:%02d",$year,$mon,$day,$hour,$min,$sec);

my %spam = ( lang => 1, link => 0, url => 0 ); # lang=1=英語っぽい、後で日本語見つかれば0に

my ($field,$record,$buffer,$mailfrom,$prev_name,$check_values);
my %form;

#==========================================
#  MAIN
#==========================================
getQuery();
main();
exit;

sub main {
  if ($ENV{'QUERY_STRING'} && $ENV{'QUERY_STRING'} eq 'download'
      && defined $conf{'log_passwd'} && $conf{'log_passwd'} ne '' 
      && ($form{'password'}||'') eq $conf{'log_passwd'}) {
    download();
  }
  elsif ($ENV{'QUERY_STRING'} && $ENV{'QUERY_STRING'} eq 'download') {
    downloadscreen();
  }
  else {
    send_flow();
  }
}

#------------------------------------------
#  送信フロー
#------------------------------------------
sub send_flow {
  if (spamcheck()) {
    if (!$conf{'debug'}) {
      my @mailto = split /,/, $conf{'mailto'};
      if (@mailto) {
        serials();
        # 差出人チェック（メールアドレス体裁でなければ管理宛先をFromに）
        if ($mailfrom !~ /^[A-Za-z0-9.\-\_\+]+\@[A-Za-z0-9.\-\_]+$/) {
          $mailfrom = $mailto[0];
        }

        # 管理者向け
        my $admin_subject = mime_b64_header($conf{'subject'});
        my $admin_body    = $posted_body . admin_tailinfo();
        for my $to (@mailto) {
          sendmail_utf8_b64($to, $mailfrom, $admin_subject, $admin_body);
        }

        # 自動返信
        if ($mailfrom ne $mailto[0] && $conf{'res_subject'} ne '' && $conf{'res_body'} ne '') {
          my $res_subject = mime_b64_header($conf{'res_subject'});
          my $res_body    = $conf{'res_body'};
          $res_body       =~ s/<resbody>/$posted_body/;
          sendmail_utf8_b64($mailfrom, $mailto[0], $res_subject, $res_body);
        }

        # ログ保存（任意機能）
        logfileCreate();

        # 完了リダイレクト
        refresh($conf{'thanks'});
      }
    } else {
      debug();
    }
  } else {
    spamerror();
  }
}

#------------------------------------------
#  スパムチェック
#------------------------------------------
sub spamcheck {
  # 日本語（非ASCII）を含めば lang=0
  # → getQuery 内で判定済み

  return 0 if ($spam{'lang'} && $conf{'language_check'});
  return 0 if ($spam{'link'} && $conf{'spam_block'});
  return 0 if ($spam{'url'}  && $conf{'spam_url_block'});

  if ($conf{'domain_check'}) {
    my $ref = $ENV{'HTTP_REFERER'} || '';
    return 0 if ($conf{'domain'} && index($ref, $conf{'domain'}) == -1);
  }
  return 1;
}

#------------------------------------------
#  通し番号
#------------------------------------------
sub serials {
  my $path = $conf{'serial_file'};
  if (-f $path) {
    my $serial = loadline($path);
    $serial = 0 unless defined $serial && $serial =~ /^\d+$/;
    my $serial_number = sprintf("%04d", $serial);
    push @field, "SERIAL";
    push @csv,   $serial_number;
    $form{"serial"} = $serial_number;
    $conf{"subject"}     = "[$serial_number] " . $conf{"subject"};
    if ($conf{'subject_serial'}) {
      $conf{"res_subject"} = "[$serial_number] " . $conf{"res_subject"};
    }
    $serial++;
    saveline($path, $serial);
  }
}

#------------------------------------------
#  受信データ取得
#------------------------------------------
sub getQuery {
  if (($ENV{'REQUEST_METHOD'}||'') eq 'POST') {
    read(STDIN, $buffer, $ENV{'CONTENT_LENGTH'});
  } else {
    $buffer = $ENV{'QUERY_STRING'} || '';
  }
  my @pairs = split /&/, $buffer;

  for my $pair (@pairs) {
    my ($name,$value) = split /=/, $pair, 2;
    $name  =~ tr/+/ /;
    $value =~ tr/+/ /;
    $name  =~ s/%([A-Fa-f0-9]{2})/pack('C',hex($1))/eg;
    $value =~ s/%([A-Fa-f0-9]{2})/pack('C',hex($1))/eg;

    next if !defined $name;
    next if $name eq '' || $name eq 'Submit' || $name eq 'confirm_email' || $name eq 'x' || $name eq 'y';

    if ($name eq 'email') {
      $posted_body .= "\n[ ${name} ] ${value}";
      push @field, $name;
      push @record, $value;

      $mailfrom = $value;
      $mailfrom =~ s/[\s\r\n\t]//g;
    }
    else {
      my $crr = (index($value, "\n") > -1) ? "\n" : "";
      if ($name ne $prev_name) {
        $posted_body .= "\n[ ${name} ] ${crr}${value}${crr}";
        push @field,  $name;
        push @record, $value;
      } else {
        $posted_body .= "、${value}";
        $record[-1]  .= "、${value}";
      }
    }

    # 日本語(非ASCII)が1つでもあれば lang=0
    if ($value =~ /[^\x00-\x7F]/) {
      $spam{'lang'} = 0;
    }
    # スパムワード
    if ($value =~ /\[\/url\]/i || $value =~ /\[\/link\]/i || $value =~ /<\/a>/i) {
      $spam{'link'} = 1;
    }
    if ($value =~ m{https?://}i) {
      $spam{'url'} = 1;
    }

    $check_values .= ($value // '');
    $form{$name}  .= ($value // '');
    $prev_name     = $name;
  }

  # 管理情報（送信者環境）
  push @field, "HOST NAME";   push @record, remote_hostname();
  push @field, "IP ADDRESS";  push @record, ($ENV{'REMOTE_ADDR'}||'');
  push @field, "USER AGENT";  push @record, ($ENV{'HTTP_USER_AGENT'}||'');
  push @field, "HTTP REFERER";push @record, ($ENV{'HTTP_REFERER'}||'');

  $field  = '"' . join('","', @field)  . '"' . "\n";
  $record = '"' . join('","', @record) . '"' . "\n";
  $field .= $record;
}

#------------------------------------------
#  末尾の環境情報（管理者メール用）
#------------------------------------------
sub admin_tailinfo {
  my $name = remote_hostname();
  my $txt  = '';
  $txt .= "\n\n[ HOST NAME ] $name\n";
  $txt .= "[ IP ADDRESS ] "  . ($ENV{'REMOTE_ADDR'}||'')      . "\n";
  $txt .= "[ USER AGENT ] "  . ($ENV{'HTTP_USER_AGENT'}||'')  . "\n";
  $txt .= "[ HTTP REFERER ] ". ($ENV{'HTTP_REFERER'}||'');
  return $txt;
}

sub remote_hostname {
  my $ip = $ENV{'REMOTE_ADDR'} || return '';
  my @addr = split /\./, $ip;
  my $packed = eval { pack('C4', @addr) } || return '';
  my ($name) = gethostbyaddr($packed, 2);
  return $name || '';
}

#------------------------------------------
#  メール送信（UTF‑8 / Base64）
#------------------------------------------
sub sendmail_utf8_b64 {
  my ($mailto,$mailfrom,$subject_b64,$body_utf8) = @_;

  # Yahooジオプラス互換（不要）
  if ($conf{'geoplus'}) { $mailfrom = (split /,/, $conf{'mailto'})[0]; sleep 1; }

  my $body_b64 = encode_base64(encode('UTF-8', $body_utf8), '');

  open(my $MAIL, "| $conf{'sendmail'} -f $mailfrom -t") or return;
  print $MAIL "To: $mailto\n";
  print $MAIL "Errors-To: $mailto\n";
  print $MAIL "From: $mailfrom\n";
  print $MAIL "Subject: $subject_b64\n";
  print $MAIL "MIME-Version: 1.0\n";
  print $MAIL "Content-Type: text/plain; charset=UTF-8\n";
  print $MAIL "Content-Transfer-Encoding: base64\n";
  print $MAIL "X-Mailer: Web Mail Delivery System\n\n";
  print $MAIL $body_b64 . "\n";
  close($MAIL);
}

# RFC 2047 (Bエンコード) の単純実装
sub mime_b64_header {
  my ($str) = @_;
  my $b64 = encode_base64(encode('UTF-8', $str), '');
  return "=?UTF-8?B?$b64?=";
}

#------------------------------------------
#  ログ保存（任意）
#------------------------------------------
sub logfileCreate {
  return unless defined $conf{'log_file'} && defined $conf{'log_passwd'} && $conf{'log_file'} ne '' && $conf{'log_passwd'} ne '';

  my $path = $conf{'log_file'};
  my $to_write = $record; # CSVのレコード行のみ追記
  _append_file($path, $to_write);
}

#------------------------------------------
#  リダイレクト
#------------------------------------------
sub refresh {
  my ($url) = @_;
  print "Location: $url\n\n";
}

#------------------------------------------
#  ダウンロード画面/処理（任意）
#------------------------------------------
sub downloadscreen {
  print "Content-type: text/html; charset=UTF-8\n\n";
  print <<'HTML';
<!doctype html><html><head><meta charset="UTF-8"><title>mode::logfile download</title>
<style>*{font-family:Arial,Helvetica,sans-serif;font-size:12px;}</style></head><body>
<h1 style="font-size:21px;color:#232323;">mode::logfile download</h1>
<form name="getLogs" action="" method="POST">
  PASSWORD <input type="password" name="password" style="ime-mode: disabled;width: 300px;">
  <input type="submit" value="GET LOG FILE">
</form></body></html>
HTML
}

sub download {
  my $path = $conf{'log_file'};
  return unless $path && -f $path;
  chmod 0777, $path;
  print "Content-type: application/octet-stream; name=\"$path\"\n";
  print "Content-Disposition: attachment; filename=\"$conf{'download_file_name'}\"\n\n";
  open(my $IN, '<', $path);
  print <$IN>;
  close($IN);
  chmod 0600, $path;
}

#------------------------------------------
#  便利関数（簡易ファイルIO）
#------------------------------------------
sub loadline {
  my ($path) = @_;
  return 0 unless -f $path;
  chmod 0777, $path;
  open(my $FH, '<', $path) or return 0;
  my $str = <$FH>;
  close($FH);
  chmod 0600, $path;
  $str =~ s/\D//g if defined $str;
  return $str || 0;
}

sub saveline {
  my ($path,$str) = @_;
  chmod 0777, $path;
  open(my $FH, '>', $path) or return;
  print $FH $str;
  close($FH);
  chmod 0600, $path;
}

sub _append_file {
  my ($path,$str) = @_;
  my $exists = -f $path;
  chmod 0777, $path if $exists;
  open(my $FH, '>>', $path) or return;
  print $FH $str;
  close($FH);
  chmod 0600, $path;
}

#------------------------------------------
#  画面：スパムブロック表示 / デバッグ
#------------------------------------------
sub spamerror {
  print "Content-type: text/html; charset=UTF-8\n\n";
  print <<"HTML";
<!doctype html><html><head><meta charset="UTF-8"><title>SPAM BLOCK</title></head>
<body><h1>SPAM BLOCK</h1><p>$conf{'spam_message'}</p></body></html>
HTML
}

sub debug {
  print "Content-type: text/html; charset=UTF-8\n\n";
  print <<"HTML";
<!doctype html><html><head><meta charset="UTF-8"><title>DEBUG</title></head>
<body><h1>DEBUG</h1><pre>$posted_body</pre></body></html>
HTML
}

1;
