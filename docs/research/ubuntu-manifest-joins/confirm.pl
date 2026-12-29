use strict;
use warnings;
use Dpkg::Version qw(version_compare);
use JSON::PP;
use File::Basename;
sub readfile { open my $f,'<',$_[0] or die; local $/; return scalar <$f>; }
my $d=decode_json(readfile('input/notices.json'));
my (@cases,@hits);
for my $file (glob('input/*_*')) {
  my $img=basename($file);
  my ($series)=split '_',$img;
  my %inventory;
  for (split /\n/,readfile($file)) {
    next if /^snap:/;
    /^([a-z0-9.+-]+)(:amd64)?\s+(\S+)$/ or die $_;
    die if exists $inventory{$1};
    $inventory{$1}=[$1.($2 // ''),$3];
  }
  for my $u (keys %$d) {
    my $n=$d->{$u};
    my $g=$n->{published} lt '2026-12-29'?'previous':'current';
    my $rows=$n->{releases}{$series};
    for my $v (0,1) {
      my @start=($g,$u,$img,$v);
      if (!defined $rows) {push @cases, join(',',@start,'NA','','','',''); next;}
      my ($raw,$count,$joined,$new)=(0,0,0,0);
      for my $p (@$rows) {
        next if $v and !$p->{is_visible};
        ++$count;
        my $name=$p->{name};
        next unless exists $inventory{$name};
        ++$joined;
        my ($token,$version)=@{$inventory{$name}};
        my $smaller=version_compare($version,$p->{version})<0?1:0;
        my $same=$name eq $token?1:0;
        $raw+=$same*$smaller; $new+=$smaller;
        push @hits,join(',',$u,$img,$token,$version,$name,$p->{version},$p->{pocket},$p->{is_visible}?1:0,$same,$smaller) unless $v;
      }
      push @cases,join(',',@start,$raw?'literal':$new?'added':'none',$count,$joined,$raw,$new);
    }
  }
}
sub compare {
  my ($file,@actual)=@_;
  my @expected=split /\n/,readfile($file);
  shift @expected;
  die "$file mismatch" unless join("\n",sort @expected) eq join("\n",sort @actual);
  print "$file: ",scalar(@actual)," rows matched\n";
}
compare('cases.csv',@cases);
compare('matches.csv',@hits);
