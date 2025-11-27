#!/usr/bin/perl
use strict;
use warnings;
use utf8;
use Encode ();
use MIME::Base64 ();

#========================
# 設定
#========================
my %conf = (
    debug        => 0,  # 1=本文ダンプ, 0=メール送信
    sendmail     => '/usr/sbin/sendmail',
    mailto       => 'kuraw-h@pref.tottori.lg.jp,koshin@jp-roady.net',  # ★受信先
    thanks       => 'http://shosokai.info',
    subject      => '尚操会HPメールフォームから',
    res_subject  => '【尚操会事務局】同窓会・クラス会の開催告知を承りました',
    res_body_tpl => <<'__RES_BODY__',
この度は同窓会・クラス会の開催告知をお申込みいただきありがとうございます。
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
__RES_BODY__
    charset      => 'ISO-2022-JP', # 送信本文のcharset
);

#========================
# 小物
#========================
sub now_str {
    my ($s,$m,$h,$d,$mo,$y)=localtime;
    return sprintf("%04d-%02d-%02d %02d:%02d:%02d",$y+1900,$mo+1,$d,$h,$m,$s);
}
sub normalize_compat {
    my ($s)=@_; return '' unless defined $s;
    $s =~ tr/〜/～/;  # U+301C -> U+FF5E
    $s =~ tr/－/ー/;  # 全角マイナスを長音へ（必要なら調整）
    return $s;
}
# 件名の JIS(B64) ヘッダを自前生成（モジュール不要）
sub mime_hdr_iso2022jp {
    my ($utf8)=@_;
    my $jis = Encode::encode('ISO-2022-JP', normalize_compat($utf8));
    my $b64 = MIME::Base64::encode($jis, '');
    return "=?ISO-2022-JP?B?$b64?=";
}

#========================
# クエリ取得（元コード準拠）
#========================
my $buffer='';
if (($ENV{'REQUEST_METHOD'}||'') eq 'POST') {
    read(STDIN, $buffer, $ENV{'CONTENT_LENGTH'});
} else {
    $buffer = $ENV{'QUERY_STRING'} // '';
}
my %form;
my @pairs = split /&/, $buffer;
for my $pair (@pairs) {
    my ($k,$v)=split(/=/,$pair,2);
    for ($k,$v) {
        $_//= ''; tr/+/ /; s/%([0-9A-Fa-f]{2})/pack("C",hex($1))/eg;
        $_ = Encode::decode('UTF-8', $_);  # フォームはUTF-8
    }
    $form{$k} .= (defined $form{$k} && length $form{$k}) ? $v : $v; # checkboxes併合
}

#========================
# 本文生成（UTF-8）
#========================
my $body_utf = "【送信日時】 ".now_str()."\n";
for my $k (sort keys %form) {
    next if $k eq '';  # 念のため
    my $v = $form{$k}; $v =~ s/\r\n|\r|\n/\n/g;
    $body_utf .= "[$k] $v\n";
}
my $mailfrom = ($form{email}//''); $mailfrom =~ s/\s//g;

#========================
# デバッグ表示
#========================
if ($conf{debug}) {
    print "Content-Type: text/plain; charset=UTF-8\r\n\r\n";
    print $body_utf;
    exit;
}

#========================
# メール送信（本文: ISO-2022-JP / ヘッダ: JIS B64）
#========================
sub send_mail_jis {
    my (%a)=@_;
    my $to   = $a{to}   // $conf{mailto};
    my $from = $a{from} // $conf{mailto};
    my $subj = mime_hdr_iso2022jp($a{subject} // '');
    my $body_jis = Encode::encode('ISO-2022-JP', normalize_compat($a{body_utf}//''));

    open(my $M, "| $conf{sendmail} -f $from -t") or do {
        # 送信不能でも 500 にしない：画面へ丁寧に返す
        print "Status: 500 Internal Server Error\r\n";
        print "Content-Type: text/plain; charset=UTF-8\r\n\r\n";
        print "sendmail が起動できませんでした。\n";
        exit;
    };
    print $M "To: $to\n";
    print $M "From: $from\n";
    print $M "Subject: $subj\n";
    print $M "MIME-Version: 1.0\n";
    print $M "Content-Type: text/plain; charset=$conf{charset}\n";
    print $M "Content-Transfer-Encoding: 7bit\n";
    print $M "X-Mailer: Perl CGI\n\n";
    print $M $body_jis, "\n";
    close $M;
}

# 管理者宛
send_mail_jis(
    to       => $conf{mailto},
    from     => ($mailfrom =~ /\@/ ? $mailfrom : $conf{mailto}),
    subject  => $conf{subject},
    body_utf => $body_utf,
);

# 自動返信
if ($mailfrom =~ /\@/) {
    my $res_body = $conf{res_body_tpl}; $res_body =~ s/<resbody>/$body_utf/;
    send_mail_jis(
        to       => $mailfrom,
        from     => $conf{mailto},
        subject  => $conf{res_subject},
        body_utf => $res_body,
    );
}

#========================
# リダイレクト（厳密ヘッダ）
#========================
print "Status: 303 See Other\r\n";
print "Location: $conf{thanks}\r\n";
print "Content-Type: text/html; charset=UTF-8\r\n\r\n";
print "<html><head><meta charset=\"UTF-8\"><title>Redirect</title></head>";
print "<body><a href=\"$conf{thanks}\">移動します</a></body></html>";
exit 0;
